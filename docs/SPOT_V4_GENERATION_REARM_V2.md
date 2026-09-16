# SPOT V4 Generation-Scoped Rearm V2

## Status

```text
DEV_VERSION=4.0.0-dev.2
MODEL=SPOT_V4_GENERATION_REARM_V2
ROOM_RECOMPUTE_MODEL=SPOT_V4_FRESH_ROOM_RECOMPUTE_V2
EXECUTION_EFFECT=NONE
CANONICAL_V3335_CHANGED=NO
PRODUCTION_GATE_CHANGE=NO
ROOM_GATE_POLICY=INSIDE_ACTIVE_RESISTANCE_ONLY
ROOM_DISTANCE_HARD_GATE=FALSE
```

This module is generation-scoped recovery/requalification logic. It never creates
canonical READY, never changes exchange execution authority, and does not revive
a blocked generation.

## Why V2 exists

The retained forward evidence showed that a macro thesis may remain useful after
one trade-plan generation is blocked, while mutable blocker state can make the
whole lineage appear permanently blocked. The correct semantic unit of failure
is therefore one generation, not the entire macro lineage.

```text
macro lineage
  generation 1
    -> blocked trade plan
    -> immutable blocker snapshot
    -> historical / superseded

  generation 2 after fresh structure
    -> recompute all gates from current evidence
    -> WATCH / ARMED / V4_READY_CANDIDATE_SHADOW
```

A blocked generation is never reopened. A new generation is evaluated from fresh
causal evidence.

## Generation-scoped blocker contract

Implemented in:

```text
screener_v33/spot_v4/generation_rearm_v2.py
```

`make_blocker_snapshot()` freezes blocker attribution using:

```text
generation_id
stage
observed_at
blockers
primary_blocker
blocker_groups
snapshot_id
```

`append_blocker_snapshot()` is append-only. Later evidence can create another
snapshot or a new generation, but cannot rewrite an earlier snapshot.

## Fresh generation qualification

`evaluate_fresh_generation_rearm(prior, current)` requires a different generation
ID and evidence newer than the prior blocked/terminal generation.

A fresh generation independently revalidates:

- fresh structure / structural reset;
- fresh base, higher low, structural pullback or accepted retest;
- EMA13 hold >=4 closed bars on 5M or 15M;
- continuation acceptance proxy;
- current trigger confirmation;
- support and support maturity;
- risk geometry and stop safety;
- SMC direction;
- market guard and data freshness;
- anti-chase;
- fresh S/R evidence and active-resistance containment;
- current-generation CVD confirmation.

A fully qualified result is only:

```text
V4_READY_CANDIDATE_SHADOW
```

It never creates `READY_SIGNAL`.

## Fresh room recomputation — current contract

The legacy `MIN_ROOM_PCT=4.0` value remains available only as an observability
reference for historical comparison. It is no longer a finite-distance admission
hard gate in Rearm.

Current policy:

```text
ROOM_GATE_POLICY=INSIDE_ACTIVE_RESISTANCE_ONLY
ROOM_DISTANCE_HARD_GATE=FALSE
```

Finite resistance distance is observational. A fresh generation is not blocked
only because finite room is `<4%`, is below a constructed TP1 2R edge, or is
missing while current S/R explicitly establishes that the entry is not inside
active resistance.

The generation still fails closed when:

```text
room/SR evidence was not recomputed
room/SR evidence belongs to another generation
room/SR evidence predates the trigger
entry is inside active resistance
legacy payload has room_valid=false with no explicit containment marker and room is zero/missing
```

Legacy compatibility is intentionally asymmetric. Historical materializers may
encode a finite-distance failure as `room_valid=false` without an explicit
`inside_active_resistance` field. Forward runtime evidence audited on 2026-09-16
showed:

```text
inside_active_resistance=true: 371/371 snapshots had room=0.0
legacy room_gate_pass=false but not inside: 303/303 snapshots had positive finite room
```

Therefore a positive finite room from a legacy payload is treated as
compatibility-observational, while zero/missing room without an explicit
containment marker remains fail-closed.

## CVD policy

A prior CVD blocker does not poison a fresh generation. A current-generation
bearish CVD divergence remains a confirmation blocker unless one of these is
present:

```text
explicit CVD recovery
OR
buy-volume acceleration + fresh price acceptance
```

## Shadow states

```text
V4_REARM_NOT_APPLICABLE
V4_WAIT_FRESH_GENERATION
V4_WATCH_CONFIRMATION
V4_ARMED_SHADOW
V4_BLOCKED_CURRENT_GENERATION
V4_READY_CANDIDATE_SHADOW
```

No state above is canonical READY.

## Safety invariants

Rearm V2 does not:

- reopen or mutate an old blocked generation;
- remove `INSIDE_ACTIVE_RESISTANCE` as a hard blocker;
- raise risk caps;
- weaken stop safety, SMC, support maturity, freshness or anti-chase;
- turn persistent acceptance into canonical READY;
- execute orders;
- alter BE/exchange authority;
- mutate historical blocker snapshots.

## Regression contract

Policy parity is covered by:

```text
tests/test_spot_v4_generation_rearm_v2.py
tests/test_spot_v4_rearm_policy_parity_v1.py
tests/test_spot_v4_persistent_promotion_policy_v5.py
```

Required assertions include:

```text
finite positive room below legacy 4% -> observational
missing finite room + explicit not-inside marker -> observational
inside active resistance -> hard block
zero/missing legacy room without containment marker -> fail closed
same generation cannot clear its own blocker
stale/cross-generation room evidence -> fail closed
canonical READY/live-order authority unchanged
```
