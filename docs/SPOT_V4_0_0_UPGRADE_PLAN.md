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
COUNTER_BTC_EXPANSION_OVERLAY_V1= ACTIVE SHADOW / RESEARCH CANDIDATE / NOT DEPLOYED
FINAL_LIVE_PROMOTION            = HOLD
```

The active V4 generation-scoped correction remains the PAPER decision owner. Telegram Monitoring Context V5 is a presentation successor only and does not change that strategy ownership. Counter-BTC is research-only market context and does not own READY, Rise Profile or Entry Planner decisions.

Current operational truth is synchronized in:

- `../README.md`
- `../RELEASE_MANIFEST.md`
- `ARCHITECTURE.md`
- `SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`
- `SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1.md`
- `DOCUMENTATION_SYNC_POLICY.md`

## Source-of-truth and version-evolution rule

```text
known weakness in version N
        ↓
forensic diagnosis
        ↓
validated correction
        ↓
reviewed exact SHA
        ↓
PAPER/runtime change only when promotion criteria are satisfied
```

Negative research results remain constraints; they are not reasons to tune thresholds until a desired historical fit appears.

## P0 — Active generation-scoped rearm architecture

Current PAPER semantics retain stable lineage/generation/plan identity, generation-scoped blockers, fresh-generation rearm, fresh base/higher-low continuation acceptance, EMA13 hold where required, fresh room recomputation preserving the 4% minimum, and current risk/stop, SMC, freshness, CVD and anti-chase validation.

```text
GENERATION_SCOPED_BLOCKER_OWNERSHIP = ACTIVE PAPER
FRESH_GENERATION_REARM              = ACTIVE PAPER
FRESH_ROOM_RECOMPUTE                = ACTIVE PAPER
IMMUTABLE_BLOCKER_SNAPSHOT          = ACTIVE PAPER
STABLE LINEAGE/GENERATION/PLAN IDs  = ACTIVE PAPER
```

## P1 — Telegram Monitoring Context V5

Presentation successor:

```text
PRESENTATION_VERSION  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION     = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL       = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
RUNTIME_PATCH         = SPOT_V4_RC1_TELEGRAM_MONITORING_CONTEXT_V5
```

V5 adds immutable detection time/price, latest observation/time, opportunity age, optional setup context and causal structure rendering while preserving canonical READY semantics.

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

V5 may be activated only after targeted tests, existing Telegram regressions, documentation sync, exact-SHA freeze, runtime hash parity, presentation probe and retained receipt all pass.

## P2 — Entry timing research

```text
RC1_ENTRY_TIMING_FORENSIC          = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1           = HOLD
RC2_MULTI_GENERATION_REPLAY_V2     = HOLD
```

Lower-timeframe timing evidence does not become active simply because Telegram exposes more timing context.

## P3 — Invalidation / plan geometry research

```text
GENERATION_ANCHORED_INVALIDATION_R1 = HOLD
FULL_PLAN_RECOMPUTE_R2              = HOLD
```

Stop widening or full-plan recomputation is not promoted by V5 or Counter-BTC research.

## P4 — Direction / execution taxonomy research

```text
READY_DIRECTION_QUALITY_V1    = HOLD
EXECUTION_FAILURE_TAXONOMY_V1 = HOLD
```

No candidate direction filter is promoted by V5.

## P5 — Admission / maturation research

```text
ADMISSION_LATENCY_FORENSIC_V1 = COMPLETE / BOTTLENECK CONFIRMED
FAIR_ADMISSION_SCHEDULER_V1   = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_V3       = ACTIVE SHADOW / RESEARCH
```

## P6 — Adaptive targets / profit lock

```text
ADAPTIVE_TARGET_RESEARCH = ACTIVE SHADOW / RESEARCH
AUTO_EXECUTION_CHANGE    = HOLD / NOT PROMOTED
```

## P7 — Signal-plane compatibility

```text
BOTTRADE-SPOT
  RESEARCH SIGNAL -> SIMULATE only
  CANONICAL READY -> existing execution intake

BOTTRADE-EXECUTE
  SIMULATE / SANDBOX routing

LIVE -> HARD BLOCK
```

## P8 — Counter-BTC market/regime overlay research

`SPOT_V4_COUNTER_BTC_EXPANSION_OVERLAY_SHADOW_V1` tests whether Spot can preserve a second LONG opportunity source during strict BTC-down conditions without replacing existing profile/strategy/entry ownership.

Correct placement:

```text
Early Detection
  -> exact Macro Context
  -> Strategy Matrix
  -> Rise Profile V1/V2/V3
  -> COUNTER_BTC_EXPANSION market overlay
  -> Entry Planner
  -> RESEARCH SIGNAL / SIMULATE only
```

The overlay may label `ACTIVE_COUNTER_BTC_LEADER` or `BTC_PULLBACK_CONTINUATION`, but must preserve `primary_profile`, Strategy Matrix cell and Entry Planner entry-policy ownership.

The current same-cohort forensic replay uses `lanes.FILTERED_EARLY_ENTRY.eligible=true` as the exact denominator: 37 eligible, 13 strict BTC-down, 10 terminal, 4 terminal MFE >=4%. The current overlay hypothesis selects those four terminal >=4% rows and no <4% terminal rows, but this is **in-sample forensic evidence**, not validated WR. None of the selected terminal rows reached >=8%.

Activation state remains:

```text
SOURCE_IMPLEMENTED          = YES
PROSPECTIVE_RUNTIME_ACTIVE  = NO
FORWARD_WATERMARK_CREATED   = NO
HISTORICAL_BACKFILL         = NO
CANONICAL_READY_MUTATION    = NO
PRIMARY_PROFILE_MUTATION    = NO
STRATEGY_MUTATION           = NO
EXECUTION_EFFECT            = NONE
```

Before forward activation:

1. targeted overlay tests PASS;
2. documentation sync PASS;
3. exact reviewed SHA is frozen;
4. activation watermark is created at activation time;
5. only post-watermark eligible detections are registered;
6. registrations preserve exact source Rise Profile and Strategy Matrix state and contain no outcome fields;
7. exact Macro Context uses event-time-safe `detection_id` joins;
8. no existing Rise Profile cohort is reset or backfilled;
9. operational activation receipt is retained.

Only independent forward evidence may later justify connecting this overlay to canonical paper signal production or exit-policy research.

## Current PAPER acceptance discipline

1. freeze evidence;
2. diagnose the exact defect;
3. preserve correct behavior as explicit controls;
4. reject non-discriminative rules;
5. keep presentation, admission, direction, timing, regime and exit research separate;
6. require point-in-time evidence for successor decision rules;
7. run targeted/full regression as appropriate;
8. update mandatory documentation in the same branch;
9. freeze the exact reviewed SHA;
10. deploy only after the relevant gate passes;
11. retain receipt and rollback evidence.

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

Every material strategy/rearm/target/lifecycle/version/presentation/scheduler/research-contract change must update this document plus `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, `ARCHITECTURE.md`, and affected domain documentation in the same branch/PR.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).
