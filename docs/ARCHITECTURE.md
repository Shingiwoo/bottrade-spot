# SPOT V4 Current Architecture

## Status

```text
ACTIVE_STRATEGY       = 4.0.0-rc1-paper
ACTIVE_RUNTIME        = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE        = PAPER_ONLY
LIVE_TRADING          = false
BLOCK_LIVE_ORDER      = true
STRATEGY_COHORT       = 2026-08-13T08:08:14Z
```

The active runtime is a frozen Git snapshot. `/home/bottrade-spot-sync` is a mutable preparation/research workspace and is not the production source at runtime.

## Ownership model

```text
Binance Spot public data
        ↓
V4 native discovery
        ↓
V4 tracker / recent-discovery pool
        ↓
V4 bounded admission scheduler
        ↓
V4 generation evaluator
        ↓
WATCH / ARMED / BLOCKED CURRENT GENERATION
        ↓
fresh-generation rearm
        ↓
canonical V4 PAPER READY
        ├── Telegram presentation adapter
        └── immutable paper freeze
                 ↓
           settlement / cohort evidence
                 ↓
              research
```

Canonical owners:

| Domain | Owner |
|---|---|
| Discovery mutable state | V4 |
| Admission scheduler | V4 RC1 |
| WATCH / ARMED lifecycle | V4 |
| Generation/rearm qualification | V4 |
| Canonical paper READY | V4 |
| Paper candidate freeze | V4 |
| Settlement/outcome | V4 |
| Telegram delivery | V4 presentation adapter |
| Live Binance orders | NONE |

## Strategy Matrix partial-promotion research path

```text
V4 discovery / opportunity evidence
        ↓
Strategy Matrix Shadow V1
        ↓
P1 Promotion Registry V1                  ✅
        ↓
P2 Conservative Strategy Arbitrator V1    ✅
        ↓
P3 Causal Provenance Gate V1              deployed / forward acceptance pending
        ↓
P4 15M/1H Entry Timing + Entry Planner
        ↓
P5 Rise Profile mapping
        ↓
P6 Final Qualification
        ↓
P7 Profile-Specific Exit
        ↓
P8 Paired PROD Shadow
        ↓
P9 Partial PROD Cutover — explicit acceptance only
```

P1/P2 are merged through PR #16 (`main=0cba6211ab3e9d41246b28969078c38db53d5691`). The arbitrator does not invent lane precedence. A same-family multi-lane match produces `LANE_CONFLICT_SHADOW`; multiple promotable families produce `STRATEGY_CONFLICT_SHADOW`; unknown cells fail closed. Even an unconflicted route remains `READY_ALLOWED=false` and `EXECUTION_EFFECT=NONE`.

## P3 causal provenance boundary

P3 does not detect market structure. It validates native forward provenance emitted upstream and requires exact symbol + `detection_id` identity.

Required fields:

```text
first_choch_tf
first_choch_at
first_choch_price
first_bos_tf
first_bos_at
first_bos_price
entry_trigger_tf
entry_trigger_type
entry_trigger_at
```

Required ordering:

```text
CHOCH < BOS <= ENTRY_TRIGGER <= PROVENANCE_DECISION <= GATE_OBSERVATION
```

`SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1` schema `1.1.0` repairs the upstream trigger-timestamp omission. It supports explicit `entry_trigger_at`; otherwise it freezes the existing caller decision/acceptance timestamp as `entry_trigger_at` and records `entry_trigger_at_source=DECISION_AT_CALLER_TRIGGER_BOUNDARY`. Macro Scalp receives `DECISION_TIME_CAUSAL_GEOMETRY_READY` when no explicit trigger type exists. Continuation preserves its explicit trigger type.

This is additive observability. Existing frozen paper signal rows are not rewritten or backfilled. P3 accepts schemas `1.0.0` and `1.1.0`, but both must satisfy the same nine-field contract; therefore legacy incomplete rows remain rejected.

P3 safety boundary:

```text
EXECUTION_EFFECT=NONE
READY_ALLOWED=false
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SELECTION_USES_OUTCOME=NO
HISTORICAL_STRUCTURE_RECONSTRUCTION=NO
```

P3 is autonomous every five minutes with a `flock` collision guard and runs downstream of P2. It may only expose `p4_shadow_eligible=true`; it cannot issue READY.

Exact deployed component identity:

```text
SERIALIZER_GIT_BLOB=946436bb75b9ea80a6f6bef6605d122d3ac32d50
GATE_GIT_BLOB=3f3d50fb7b2d1bb48f545e1f0744012332b09531
GIT_RUNTIME_BLOB_PARITY=PASS
```

## Telegram presentation plane

The presentation plane is downstream of strategy state and upstream only of Telegram delivery. It is not part of qualification.

```text
V4 WATCH / ARMED event
        ↓
observation snapshot
        ↓
Telegram presentation adapter
        ↓
HM_EARLY_WATCH
        ↓
🚀 PEMANTAUAN AWAL
```

READY stays separate:

```text
V4 canonical READY
        ↓
existing canonical READY formatter
        ↓
HM_SMC_CONFIRMED
        ↓
🔥 SIAP ENTRY
```

## Telegram Monitoring Context V5

```text
PRESENTATION_VERSION  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION     = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL       = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
```

V5 adds observational context to pre-READY messages only. Detection facts, current market observations, causal structure, and Telegram delivery metadata remain separate namespaces.

### No-invention rule

The presentation adapter may render causal structure only when the stage event contains the corresponding native fields. If those fields are absent:

```text
Struktur causal: BELUM TERSEDIA
```

A generic structure score must never be converted into a synthetic CHoCH/BOS timestamp. P3 follows the same no-invention principle.

## Telegram delivery state

The existing delivery engine keeps one editable canonical message per coin/topic/episode, message ID, first-send/edit timestamps, material hash/deduplication, debounce, history, and close/archive behavior.

## Generation-scoped strategy semantics

A lineage may contain multiple structural generations:

```text
LINEAGE
  ├── GENERATION 1 -> blocked / terminal
  ├── GENERATION 2 -> fresh structure
  └── GENERATION 3 -> later fresh structure
```

Blockers and terminal outcomes are generation-scoped. Fresh generations recompute structure, room, support/invalidation, risk, SMC, freshness, CVD and anti-chase.

Identity hierarchy remains:

```text
lineage_id
  -> generation_id
       -> plan_snapshot_id
```

## Active safety invariants

```text
MIN_ROOM_PCT        = 4.0
MIN_REWARD_RISK     = 2.0
LIVE_TRADING        = false
BLOCK_LIVE_ORDER    = true
```

Current research does not silently promote new thresholds, fast-entry replacements, stop widening, scheduler changes, dynamic-HL policy or live execution.

## Research boundary

```text
ENTRY_TIMING_FORENSIC                  = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_V1                      = HOLD
RC2_MULTI_GENERATION_V2                = HOLD
ANCHORED_INVALIDATION_R1               = HOLD
FULL_PLAN_RECOMPUTE_R2                 = HOLD
READY_DIRECTION_QUALITY_V1             = HOLD
EXECUTION_FAILURE_TAXONOMY_V1          = HOLD
FAIR_ADMISSION_SCHEDULER_SHADOW        = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_FORENSIC_V3       = ACTIVE SHADOW / RESEARCH
STRATEGY_MATRIX_PROMOTION_ARBITRATOR   = DEPLOYED RESEARCH OBSERVER
CAUSAL_PROVENANCE_GATE_V1              = DEPLOYED / FORWARD ACCEPTANCE PENDING
```

## Signal-plane boundary

```text
BOTTRADE-SPOT
  Signal Plan
    ├─ RESEARCH SIGNAL -> SIMULATE only
    └─ CANONICAL READY -> existing execution intake

BOTTRADE-EXECUTE
  execution policy/routing
    ├─ SIMULATE
    └─ SANDBOX -> Demo/Testnet

LIVE -> HARD BLOCK
```

P3 may authorize only downstream shadow evaluation. It does not grant Demo/Testnet/Live permission.

## Deployment / provenance rule

Material runtime/research changes require:

1. reviewed source identity;
2. targeted regression PASS;
3. documentation sync PASS;
4. runtime file/hash parity PASS;
5. existing READY/safety behavior unchanged;
6. retained backup and deployment receipt;
7. post-deploy service/observer probe PASS.

## Documentation ownership

Architecture/promotion changes synchronize:

- `README.md`
- `CHANGELOG.md`
- `RELEASE_MANIFEST.md`
- `docs/ARCHITECTURE.md`
- `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`
- `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1.md`
- affected presentation/domain documents.

See `DOCUMENTATION_SYNC_POLICY.md`.
