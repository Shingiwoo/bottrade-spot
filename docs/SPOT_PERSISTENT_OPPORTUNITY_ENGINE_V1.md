# Spot V4 Persistent Opportunity Engine V1

## Status

`SPOT_V4_PERSISTENT_OPPORTUNITY_ENGINE_V1` is **research-only**.

It is the Phase-2 consumer of `SPOT_OPPORTUNITY_RECALL_DATASET_V1`. It does not change canonical READY, production strategy thresholds, paper execution, Telegram, or live-order behavior.

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## Problem

Spot can discover a symbol well before a material move but lose the relationship between that early opportunity and a later tradable structure. A generation change or long quiet period must not automatically destroy the opportunity thesis.

The required distinction is:

```text
LINEAGE   = persistent
STRUCTURE = dynamic / recomputed
```

The engine therefore keeps one opportunity identity alive across child generations until there is a genuine hard invalidation.

## State machine

```text
DETECTED
  ↓
OPPORTUNITY_ACTIVE
  ├─ DORMANT
  ├─ BASE_FORMING
  ├─ REACCUMULATION
  ├─ PRE_IGNITION
  ├─ STRUCTURE_FORMING
  ├─ ENTRY_WINDOW
  └─ INVALIDATED
```

Time alone does not invalidate an opportunity.

A new `generation_id` is retained as child evidence and does not split the stable opportunity lineage.

## Dynamic requalification

Every observation is treated as new causal evidence. The research path may move from dormant/base states into pre-ignition and later into a tradable structure without creating a new opportunity solely because several hours or days elapsed.

For FAST/MEDIUM research:

```text
15M = primary structure
5M  = execution precision
1H  = context / confidence
```

A 1H confirmation is explicitly non-blocking and cannot move the first 15M+5M entry-window timestamp forward.

## Blocker semantics

### Hard invalidation

These terminate the opportunity thesis:

```text
STRUCTURAL_INVALIDATION
DELISTED
MARKET_UNAVAILABLE
HARD_PROVENANCE_RESET
```

### Hard execution blockers

These prevent an `ENTRY_WINDOW` at the current observation but do **not** automatically kill the persistent opportunity:

```text
LIQUIDITY
RISK_CAP
SEVERE_CHASE
DATA_FRESHNESS
MARKET_HARD_RISK
```

### Soft structural evidence

These are recorded but are not universal entry vetoes in V1:

```text
PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED
TRIGGER_CONFIRMATION_REQUIRED
SUPPORT_MATURITY
SMC_CONFIRMATION_REQUIRED
```

The classification is intentional because forensic evidence shows persistent acceptance can dominate delayed/missed movers. It must be tested as strategy/profile evidence rather than retained as an unconditional all-AND blocker.

## VET regression contract

VET is the mandatory delayed-ignition fixture:

```text
13 Aug detection
  ↓
DORMANT / BASE
  ↓
19 Aug PRE_IGNITION
  ↓
15M structure
  ↓
5M execution / retest
  ↓
ENTRY_WINDOW
```

The opportunity ID must remain stable across child generations. A six-day delay must not create a new thesis merely because time elapsed.

The fixture does **not** authorize a production VET trade. It verifies lifecycle continuity and causal requalification semantics.

## Phase-1 acceptance dependency

Before this engine is used in paired replay, the dataset gate must report:

```text
EPISODE_IDENTITY=PASS
CAUSAL_ORDERING=PASS
DEDUP=PASS
WINNER_CONTROL_COHORT=PASS
VET_FIXTURE=PASS
PHASE1_ACCEPTANCE=PASS
```

The acceptance runner is:

```text
scripts/spot_v4_opportunity_recall_acceptance_v1.py
```

It rejects duplicate episode keys, stage-time regressions, threshold timestamps before detection, cross-episode generation collisions, missing winner/control populations, and missing VET fixture evidence.

## Next stage

Once Phase 1 is PASS and this FSM is validated on real runtime evidence, the next research stage is paired causal replay:

```text
CURRENT CANONICAL
        vs
PERSISTENT OPPORTUNITY + ENTRY ENGINE V2
```

Primary metrics:

```text
ENTRY_BEFORE_FIRST_4PCT
ENTRY_BEFORE_FIRST_8PCT
NEVER_ENTRY_RATE
LATE_ENTRY_RATE
MOVE_CONSUMED_AT_ENTRY
TP1_FIRST
STOP_FIRST
MFE
MAE
SEVERE_CHASE_RATE
```

Initial timing objective remains:

```text
median move_consumed_at_entry < 3%
```

No production policy change is permitted from this module alone.
