# SPOT V4.0.0 Upgrade Program

## Current status

This document records current V4 operational ownership plus active/hold research boundaries.

```text
TARGET_FAMILY                   = 4.0.0
ACTIVE_STRATEGY_VERSION         = 4.0.0-rc1-paper
ACTIVE_RUNTIME                  = /home/coin_screener_v4_0_0_rc1_1
ARCHITECTURE_VERSION            = SPOT_V4_GENERATION_SCOPED_REARM_V2
EXECUTION_MODE                  = PAPER_ONLY
LIVE_TRADING                    = false
BLOCK_LIVE_ORDER                = true
STRATEGY_COHORT_CUTOVER         = 2026-08-13T08:08:14Z
TELEGRAM_PRESENTATION_V5        = REVIEWED SOURCE / DEPLOY AFTER GATES
ENTRY_TIMING_FORENSIC           = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1        = HOLD
RC2_MULTI_GENERATION_REPLAY_V2  = HOLD
ANCHORED_INVALIDATION_R1        = HOLD
FULL_PLAN_RECOMPUTE_R2          = HOLD
READY_DIRECTION_QUALITY_V1      = HOLD
EXECUTION_FAILURE_TAXONOMY_V1   = HOLD
FAIR_ADMISSION_SCHEDULER_V1     = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_V3         = ACTIVE SHADOW / RESEARCH
MATRIX_PROMOTION_ARBITRATOR_V1  = DEPLOYED RESEARCH OBSERVER
CAUSAL_PROVENANCE_GATE_V1       = DEPLOYED / FORWARD ACCEPTANCE PENDING
FINAL_LIVE_PROMOTION            = HOLD
```

The active V4 generation-scoped correction remains the PAPER decision owner. P1–P3 research components do not replace canonical READY ownership.

## Strategy Matrix partial-promotion program — P1 through P9

```text
P1 Promotion Registry                    = PASS
P2 Strategy Arbitrator                   = PASS / LOGIC + RUNTIME
P2.1 Git ↔ runtime parity                = PASS
P2.2 autonomous observer                 = PASS
P2.3 deployment receipt                  = PASS
P2.4 PR / merge main                     = PASS — PR #16 / 0cba6211ab3e9d41246b28969078c38db53d5691
P3 Causal Provenance Gate                = DEPLOYED REPAIR / FORWARD ACCEPTANCE PENDING
P4 15M/1H Entry Timing + Entry Planner   = BLOCKED FROM PROD AUTHORITY UNTIL P3 PASS
P5 Rise Profile mapping                  = PENDING
P6 Final Qualification                   = PENDING
P7 Profile-Specific Exit                 = PENDING
P8 Paired PROD Shadow                    = PENDING
P9 Partial PROD Cutover                  = HOLD / REQUIRES EXPLICIT ACCEPTANCE
```

P1/P2 remain research routing metadata. `PROMOTION_CANDIDATE` does not mean canonical READY. P3 may only grant P4 shadow eligibility.

## P3 — Causal Provenance Gate

The P3 live audit found an upstream observability defect: old `SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1` rows could be marked complete without `entry_trigger_at`; Macro Scalp rows also lacked an explicit `entry_trigger_type`.

The repair is additive and forward-only:

```text
PROVENANCE_SCHEMA=1.1.0
ENTRY_TRIGGER_AT=explicit timestamp OR existing caller trigger/acceptance boundary
ENTRY_TRIGGER_AT_SOURCE=EXPLICIT_ENTRY_TRIGGER_AT | DECISION_AT_CALLER_TRIGGER_BOUNDARY
MACRO_FALLBACK_TRIGGER_TYPE=DECISION_TIME_CAUSAL_GEOMETRY_READY
HISTORICAL_BACKFILL=NO
```

P3 accepts source schema `1.0.0` and `1.1.0`, but both must satisfy the same native causal contract:

```text
first_choch_tf / first_choch_at / first_choch_price
first_bos_tf   / first_bos_at   / first_bos_price
entry_trigger_tf / entry_trigger_type / entry_trigger_at
```

Ordering is fail-closed:

```text
CHOCH < BOS <= ENTRY_TRIGGER <= PROVENANCE_DECISION <= GATE_OBSERVATION
```

No market-structure reconstruction, future bars, TP/SL outcomes, MFE/MAE, or terminal labels may be used to repair missing provenance.

Validation/deployment checkpoint:

```text
SERIALIZER_GIT_BLOB=946436bb75b9ea80a6f6bef6605d122d3ac32d50
GATE_GIT_BLOB=3f3d50fb7b2d1bb48f545e1f0744012332b09531
GIT_RUNTIME_BLOB_PARITY=PASS
TARGETED_ASSERTIONS=21_PASS
EXISTING_AND_INTEGRATION_DIRECT_TESTS=14_PASS
POST_DEPLOY_SERVICE_CYCLE=PASS
POST_DEPLOY_PAPER_ERROR_COUNT=0
P3_SOURCE_INTEGRITY=PASS
P3_READY_ALLOWED=false
P3_EXECUTION_EFFECT=NONE
```

P3 observer runs once every five minutes with `flock`, downstream of P2. Existing frozen signal rows remain immutable. P3 is not complete until a naturally produced forward schema-1.1 row passes the gate.

See `SPOT_V4_CAUSAL_PROVENANCE_GATE_V1.md` and `SPOT_V4_CAUSAL_PROVENANCE_GATE_V1_DEPLOY_20260910.md`.

## Source-of-truth and version-evolution rule

```text
known weakness in version N
        ↓
forensic diagnosis
        ↓
validated correction
        ↓
reviewed exact source identity
        ↓
PAPER/runtime change only when promotion criteria are satisfied
```

Negative research results remain constraints; they are not reasons to tune thresholds until a desired historical fit appears.

## Active generation-scoped rearm architecture

Current PAPER semantics retain stable lineage/generation/plan identities, generation-scoped blockers, fresh-generation rearm, continuation acceptance, EMA13 where required, 4% room minimum, risk/stop, SMC, freshness, CVD and anti-chase validation.

```text
GENERATION_SCOPED_BLOCKER_OWNERSHIP = ACTIVE PAPER
FRESH_GENERATION_REARM              = ACTIVE PAPER
FRESH_ROOM_RECOMPUTE                = ACTIVE PAPER
IMMUTABLE_BLOCKER_SNAPSHOT          = ACTIVE PAPER
```

## Telegram Monitoring Context V5

Presentation successor remains separate from P3. It may display native causal fields when present, but must render `Struktur causal: BELUM TERSEDIA` rather than infer missing CHoCH/BOS/trigger evidence.

`🔥 SIAP ENTRY` continues through the existing canonical READY formatter. P3 does not alter Telegram routing or READY geometry.

Safety declaration:

```text
STRATEGY_CHANGE         = NO
READY_POLICY_CHANGE     = NO
COHORT_RESET            = NO
RISK_CHANGE             = NO
ROOM_CHANGE             = NO
SMC_CHANGE              = NO
ANTI_CHASE_CHANGE       = NO
PAPER_SETTLEMENT_CHANGE = NO
LIVE_ORDER_CHANGE       = NO
```

## Entry timing research

```text
RC1_ENTRY_TIMING_FORENSIC          = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1           = HOLD
RC2_MULTI_GENERATION_REPLAY_V2     = HOLD
```

P4 may consume only P3-passed native provenance. Lower-timeframe timing evidence does not become active solely because provenance plumbing exists.

## Invalidation / plan geometry research

```text
GENERATION_ANCHORED_INVALIDATION_R1 = HOLD
FULL_PLAN_RECOMPUTE_R2              = HOLD
```

## Direction / execution taxonomy research

```text
READY_DIRECTION_QUALITY_V1    = HOLD
EXECUTION_FAILURE_TAXONOMY_V1 = HOLD
```

## Admission / maturation research

```text
ADMISSION_LATENCY_FORENSIC_V1 = COMPLETE / BOTTLENECK CONFIRMED
FAIR_ADMISSION_SCHEDULER_V1   = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_V3       = ACTIVE SHADOW / RESEARCH
```

## Adaptive targets / profit lock

```text
ADAPTIVE_TARGET_RESEARCH = ACTIVE SHADOW / RESEARCH
AUTO_EXECUTION_CHANGE    = HOLD / NOT PROMOTED
```

## Signal-plane compatibility

```text
BOTTRADE-SPOT
  RESEARCH SIGNAL -> SIMULATE only
  CANONICAL READY -> existing execution intake

BOTTRADE-EXECUTE
  SIMULATE / SANDBOX routing

LIVE -> HARD BLOCK
```

## Current PAPER acceptance discipline

1. freeze evidence;
2. diagnose the exact defect;
3. preserve correct behavior as explicit controls;
4. reject non-discriminative rules;
5. keep presentation, admission, direction, timing and exit research separate;
6. require point-in-time evidence for successor decision rules;
7. run targeted/integration regression as appropriate;
8. update mandatory documentation in the same branch;
9. freeze exact source identity and runtime hash parity;
10. retain receipt and rollback evidence;
11. require natural forward acceptance before declaring an evidence gate complete.

## Live promotion remains HOLD

```text
PAPER_TRADING=true
LIVE_TRADING=false
BLOCK_LIVE_ORDER=true
```

Current live-money evidence goals remain evaluation gates, not guarantees:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

## Documentation rule

Every material strategy/rearm/target/lifecycle/version/presentation/scheduler/promotion change must update this document plus `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, `ARCHITECTURE.md`, and affected domain documentation in the same branch/PR.

See `DOCUMENTATION_SYNC_POLICY.md`.
