## 2026-09-20 — Track B score closeout

```text
MODEL = SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3_SCORE
PREREG_COMMIT = fd61d180c9f2d725b7bb6dea3717571475d392bf
ELIGIBLE_ROWS = 77
DEV_BASELINE_TP1 = 20.833333%
HOLDOUT_BASELINE_TP1 = 19.230769%
PROFILE = HTF_SETUP_THEN_LTF_REACCEL
PROFILE_DEV_TP1 = 25.000000%
PROFILE_DEV_UPLIFT = +4.166667pp
PROFILE_HOLDOUT_TP1 = 26.923077%
PROFILE_HOLDOUT_UPLIFT = +7.692308pp
PROFILE_PASS = NO
PROFILE_BLOCKER_PROMOTED = 0
P3_IMPLEMENTATION_ALLOWED = NO
RUNTIME_DEPLOY = NO
SCORE_DATASET_SHA = 013bbaa47ccad31dcdcd79f3e03822e3968e8af070f34464b142c53ab2e83fd5
SCORE_FIXTURE_SHA = b3bd65f2f2911b6ed320604fcaec640f25a3d354dd5a1e6e85a58b0c67dcefb5
```

## 2026-09-20 — Track B preregistration

```text
MODEL = SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3_PREREGISTER
V31_GENERATIONS = 163
V31_FULL_PLAN_PASS = 139
STRUCTURE_AVAILABLE = 116
STRICT_CAUSAL_ELIGIBLE = 77
DEVELOPMENT = 24
HOLDOUT = 53
SCORABLE_PROFILE = HTF_SETUP_THEN_LTF_REACCEL
SCORABLE_PROFILE_DEV = 12
SCORABLE_PROFILE_HOLDOUT = 26
OUTCOME_SOURCE_READ = NO
RUNTIME_MUTATION = NO
PREREG_DATASET_SHA = 3b6e1d0e19b2370272a799cb95ccb8e9eedbaf4ef18fa03f5199b0948abd3cbc
PREREG_FIXTURE_SHA = f436d35b7a84ac15a81285598ef1b85b2af4d49476ac2a00ad5daaea7fa1d8de
```

## 2026-09-20 — Deploy closeout: Macro Target Tick Ceiling V1

```text
CODE_PR                  = 152
CODE_MERGE_SHA           = 80aef864256ddc87399c9ff0414669d1d7ca4a28
RUNTIME_SOURCE_SHA       = a722b8ff5084d3eb7a7074e489c47e76871fecc8d5c5a358001d18767dcfc6d0
RUNTIME_HASH_PARITY      = PASS
NATURAL_CYCLE            = PASS
NATURAL_EXIT_STATUS      = 0
NATURAL_ERRORS           = 0
NATURAL_SIGNAL_COUNT     = 373
SERVICE_RESTART          = NO
RUNTIME_DEPLOY           = YES
LIVE_ORDER_CHANGE        = NO
BE_CHANGE                = NO
DEPLOY_RECEIPT_SHA       = 3f9d714af6e9719c0ad3975f3df2ea65b36c2c6665236ebdc91d33eb2749b979
```

## 2026-09-20 — Macro Target Tick Ceiling V1

```text
MODEL                         = SPOT_V4_MACRO_TARGET_GEOMETRY_RECONCILIATION_V1
CURRENT_POLICY                = 2.1.0
FUTURE_STRATEGY_VERSION       = 1.2.1-paper

MACRO_FROZEN_ROWS             = 209
LEGACY_POLICY_ROWS            = 46
CURRENT_POLICY_ROWS           = 163
RAW_CONTRACT_PASS             = 163/163
TARGET_FLOOR_PASS             = 3/163
TARGET_MIN_CEIL_PASS          = 163/163
ENTRY_UNCHANGED               = 163/163
STOP_UNCHANGED                = 163/163
TARGET_DELTA                  = <=1_TICK

V32_DEFECT_RECONCILIATION     = 43 + 3 + 160 = 206
HISTORICAL_SIGNAL_REWRITE     = NO
CONTINUATION_CHANGE           = NO
ROOM_POLICY_CHANGE            = NO
LIVE_ORDER_CHANGE             = NO
BE_CHANGE                     = NO

DATASET_SHA = 3f8c36ec7854f4e89d21d4394cd8bc1713ed5efa82b665aa7dcb1b042030426b
```

## 2026-09-20 — P2 V3.2 Outcome Join + Failure Decomposition

```text
MODEL                         = SPOT_V4_P2_V3_2_OWNER_AWARE_OUTCOME_FAILURE_DECOMPOSITION_V1
AUTHORITY                     = RESEARCH_ONLY
V31_FEATURE_RECOMPUTED        = NO
V31_INDEPENDENCE_UNITS        = 957

OWNER_PLANS                   = 409
EXACT_FULL_PLAN_OUTCOME       = 372
NO_EXACT_PLAN_OUTCOME         = 37
MOVEMENT_OUTCOME_JOIN         = 794
MOVEMENT_COMPLETE_24H         = 694
MOVEMENT_WAIT_HORIZON         = 100
P0_RECOVERY_JOIN              = 99

GOOD                          = 39
TARGET_GEOMETRY_DEFECT        = 230
INVALIDATION_GEOMETRY_DEFECT  = 0
ENTRY_GEOMETRY_DEFECT         = 7
ALT_PROFILE                   = 0
MANAGEMENT_PROFILE_PRIMARY    = 0
PROFILE_BLOCKER               = 0
UNRESOLVED                    = 133
MANAGEMENT_PROFILE_CANDIDATE  = 13

CONTINUATION_GOOD             = 38/163
CONTINUATION_TARGET_DEFECT    = 24/163
CONTINUATION_ENTRY_CANDIDATE  = 7/163
MACRO_TARGET_DEFECT           = 206/209
MATRIX_EXACT_EPLR_OUTCOME     = 0/37

DATASET_SHA                   = 853aa7f5da68a73b8af93684268b0e346d4f33a0c268238b23baf5130ee0039e
RUNTIME_MUTATION              = NO
P3_IMPLEMENTATION_ALLOWED     = NO
```

## 2026-09-20 — P2 V3.1 Point-in-Time Dataset Freeze

```text
MODEL                           = SPOT_V4_P2_V3_1_MULTI_STRATEGY_POINT_IN_TIME_FULL_PLAN_DATASET_V1
AUTHORITY                       = RESEARCH_ONLY
FREEZE_AT                       = 2026-09-20T02:29:26Z
INDEPENDENCE_UNITS              = 957
DETECTION_CLUSTERS              = 794
CONTINUATION_GENERATIONS        = 163

MACRO_CONTEXT_EXACT_JOIN        = 767/794
OWNER_REGISTRATIONS             = 165
OWNER_STRUCTURE_SIGNALS         = 85
CONTINUATION_STRUCTURE          = 116/163
P3P4_ROUTES                     = 144
P3P4_PLANNERS                   = 37
FINAL_CONTRACT_LINKS            = 5

PLAN_PASS_CONTINUATION          = 139/163
PLAN_PASS_MACRO_SCALP           = 3/209
PLAN_PASS_MATRIX_PLANNER        = 37/37
OUTCOME_SOURCE_READ             = NO
POST_DECISION_FILL_IN_FEATURES  = NO

MATRIX_SOURCE_PROVENANCE        = RESTORED_BYTE_IDENTICAL
MATRIX_MODULE_SHA               = f1f261e15b4b7326bd3c2164d6e124145302f0089a73429e0ecef9c47c3e8e2c
MATRIX_RUNNER_SHA               = afc295da4d29c0ce4f1a08e83765bf27f8781470fa41fdd4ac0b295acf1f7105

DATASET_SHA                     = 21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee
RUNTIME_MUTATION                = NO
P3_IMPLEMENTATION_ALLOWED       = NO
```

## 2026-09-20 — Research manifest: Global Signal Inventory + Full-Plan Integrity Audit V1

```text
MODEL                            = SPOT_V4_GLOBAL_SIGNAL_INVENTORY_FULL_PLAN_AUDIT_V1
AUTHORITY                        = RESEARCH_ONLY
CANONICAL_MSP_SIGNALS            = 370
CONTINUATION_V4                  = 161
MACRO_SCALP_V1                   = 209
MSP_FULL_PLAN_PASS               = 167
MSP_FULL_PLAN_DEFECT             = 203

STRATEGY_MATRIX_CELLS            = 14
STRATEGY_MATRIX_BUY_ALL          = 791
P3P4_ROUTES                      = 144
P3P4_PLANNER_ARTIFACTS           = 37
P3P4_PLANNER_FULL_PLAN_PASS      = 37/37
P3P4_REVIEWABLE                  = 10
P3P4_REVIEWABLE_FULL_PLAN_PASS   = 10/10
FINAL_CONTRACT_V2                = 5
FINAL_CONTRACT_FULL_PLAN_PASS    = 5/5

CROSS_LAYER_DEDUP_REQUIRED       = YES
MATRIX_HIT_RATE_IS_TRADE_WR      = NO
PLAN_DEFECT_IS_GLOBAL_BLOCKER    = NO
P3_IMPLEMENTATION_ALLOWED        = NO
RUNTIME_MUTATION                 = NO
```

## 2026-09-20 — P2 Target Geometry Correction V1

```text
CHANGE_ID                    = P2_TARGET_GEOMETRY_CORRECTION_V1
PLAN                         = Correct successor target/outcome scoring
SECTOR_OWNER                 = Entry + Target/Exit research
CHANGE_TYPE                  = PATCH research-integrity repair
CANONICAL_BEHAVIOR_CHANGE    = NO
DIRECTLY_AFFECTED            = replay scoring + P2 evidence
INDIRECTLY_AFFECTED          = P2 promotion decision
EXPLICITLY_UNCHANGED         = runtime strategy, READY, Telegram, BE, orders
INPUT_CONTRACT_CHANGE        = NO
OUTPUT_CONTRACT_CHANGE       = YES research scoring evidence
RESEARCH_EVIDENCE            = development + frozen holdout + forward
HOLDOUT                      = corrected 0/3 TP1
FORWARD_VALIDATION           = corrected 2/5 TP1
REPLACED_RULE                = baseline TP scoring of successor entry
RETIRED_COMPONENTS           = none
ROLLBACK_TARGET              = research-only; no runtime deploy
DEPLOY_SHA                   = N/A
RUNTIME_PARITY               = unchanged
DOCUMENTATION_UPDATED        = YES

SUCCESSOR_TP1                = max(4%,2R) FROM ACTUAL SUCCESSOR ENTRY
CUMULATIVE_INDEPENDENT_N     = 8
CUMULATIVE_TP1               = 2/8 = 25%
CUMULATIVE_RETENTION         = 2/5 = 40%
P2_PROFILE_CANDIDATE         = INVALIDATED
P3_IMPLEMENTATION_ALLOWED    = NO
```

# BOTTRADE-SPOT Release Manifest

This file records **release/operational state only**. It is not a trading-rule authority.

Canonical rule definitions: [docs/canonical/](docs/canonical/README.md)

## Current operational baseline

```text
STRATEGY_VERSION = 4.0.0-rc1-paper
ACTIVE_RUNTIME   = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE   = PAPER_ONLY
LIVE_TRADING     = false
BLOCK_LIVE_ORDER = true
CANONICAL_READY_OWNER = V4 RC1 PAPER PATH
```

## Pre-gate source package — SOP V1.2 / Telegram V2 / Report V1

```text
PACKAGE                      = PRE_GATE_SOP_V1_2_TELEGRAM_V2_REPORT_V1
STATUS                       = SOURCE_MERGED_VALIDATED_NOT_DEPLOYED

SOURCE_MERGE_SHA             = 22f5fafcbb18bad6e5f557fa9e4bfbca6c1c038c\n\nSOP_ANALYSIS_PACKET_V1_2     = IMPLEMENTED_VALIDATED
TELEGRAM_PRESENTATION_V2     = IMPLEMENTED_VALIDATED
SIGNAL_PERFORMANCE_REPORT_V1 = IMPLEMENTED_VALIDATED

UNIT_REGRESSION              = 24/24 PASS
HISTORICAL_PACKET_PAIRS      = 28
HISTORICAL_ERRORS            = 0

RUNTIME_MUTATION             = NO
SERVICE_RESTART              = NO
SYSTEMD_TIMER_CHANGE         = NO
TELEGRAM_SEND                = NO
MAJOR_MOVER_PUBLIC_RETIRE    = NOT_YET
REPORT_TIMER_ACTIVATION      = NOT_YET

P2_OUTCOME_READ              = NO
P2_ARTIFACT_MUTATION         = NO
A5_3_BACKFILL                = NO
DEPLOYED                     = NO
FORWARD_CONTINUATION_VERIFIED= NO
A5_3_STATUS                  = PASS_NATURAL_FORWARD_EVIDENCE_N1
```

Deployment and public-route activation are intentionally deferred until the P2 transaction is legally finalized.

## A5.3 Causal Market Context Forward Evidence

```text
RELEASE                     = A5_3_CAUSAL_MARKET_CONTEXT_FORWARD_EVIDENCE
FINAL_STATUS                = PASS_NATURAL_FORWARD_EVIDENCE_N1

NATURAL_CONTINUATION_N      = 1
CAUSAL_JOIN_RATE            = 1/1 = 100%
RETROSPECTIVE_JOIN          = 0
POST_DECISION_CONTEXT_READ  = 0
TARGET_PARITY               = PASS

RUNTIME_MUTATION            = NO
HISTORICAL_BACKFILL         = NO
P2_OUTCOME_READ             = NO
P2_ARTIFACT_MUTATION        = NO
```

Detailed evidence: `docs/releases/A5_3_CAUSAL_MARKET_CONTEXT_FORWARD_EVIDENCE.md`.

## A5.2 Source-Neutral Causal Market Context V1

```text
RELEASE                     = A5_2_CAUSAL_MARKET_CONTEXT_V1
FINAL_STATUS                = PASS_A5_2_DEPLOYED
CANONICAL_BEHAVIOR_CHANGE   = NO
IMPLEMENTATION_PR           = 140
IMPLEMENTATION_MERGE_SHA    = 176e21f7496b3ab39b3eec7a9ddfb4d7fd3a9444
RUNTIME_GIT_PARITY          = PASS
SERVICE_RESTART             = NO
SYSTEMD_TIMER_ADDED         = NO
SPOT_TIMER_COUNT            = 12

MARKET_CONTEXT_CONTRACT     = 1.1.0
DATA_CONTRACT               = 1.3.0

CONTINUATION_IDENTITY       = generation_id
MACRO_SCALP_IDENTITY        = detection_id
CAPTURE_BOUNDARY            = BEFORE_IMMUTABLE_DECISION_SNAPSHOT_FREEZE
RETROSPECTIVE_JOIN          = FORBIDDEN
FUTURE_SOURCE_READ          = FORBIDDEN
OUTCOME_SOURCE_READ         = FORBIDDEN
HISTORICAL_BACKFILL         = NO

READY_MUTATION              = NO
STRATEGY_MUTATION           = NO
ENTRY_MUTATION              = NO
QUALIFICATION_MUTATION      = NO
TARGET_MUTATION             = NO
TELEGRAM_MUTATION           = NO
LIVE_ORDER_MUTATION         = NO
P2_OUTCOME_READ             = NO
```

Detailed release: `docs/releases/A5_2_CAUSAL_MARKET_CONTEXT_V1.md`.

## SOP Analysis Packet V1.1

```text
RELEASE                     = SOP_ANALYSIS_PACKET_V1_1
FINAL_STATUS                = PASS_SOP_ANALYSIS_PACKET_V1_1_DEPLOYED
IMPLEMENTATION_PR           = 137
IMPLEMENTATION_MERGE_SHA    = 1564d35979abc2191f099f9c9a2a8ead5f7d16f0

RUNTIME_GIT_PARITY          = PASS
SYSTEMD_TIMER_ADDED         = NO
SERVICE_RESTART             = NO
SPOT_TIMER_COUNT            = 12

CANONICAL_BEHAVIOR_CHANGE   = NO
READY_MUTATION              = NO
STRATEGY_MUTATION           = NO
PROFILE_MUTATION            = NO
ENTRY_MUTATION              = NO
QUALIFICATION_MUTATION      = NO
TARGET_MUTATION             = NO
P2_FROZEN_ARTIFACT_MUTATION = NO
P2_OUTCOME_READ             = NO
LIVE_ORDER_MUTATION         = NO
BE_AUTHORITY_MUTATION       = NO

MSP_DECISION_USES_LIFECYCLE_SOURCE = NO
DECISION_OUTCOME_LEAKAGE    = 0
TARGET_AUTHORITY_PARITY     = PASS
PACKET_IS_REPRODUCIBLE      = PASS
NATURAL_MSP_SNAPSHOT_AT_CLOSEOUT = 11
NATURAL_SAMPLE_STATUS       = PASS_NATURAL_FORWARD_EVIDENCE
```

V1.1 adds prospective immutable MSP decision snapshots and source-neutral authoritative READY normalization. Historical MSP lifecycle rows are not backfilled.

Detailed closeout: `docs/releases/SOP_ANALYSIS_PACKET_V1_1.md`.
## SOP Analysis Packet V1

```text
RELEASE                     = SOP_ANALYSIS_PACKET_V1
FINAL_STATUS                = PASS_SOP_ANALYSIS_PACKET_V1
IMPLEMENTATION_PR           = 135
IMPLEMENTATION_MERGE_SHA    = 4840b458ababd0d34efe13a793d2c60a317bb024

RUNTIME_PATH                = /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sop_analysis_packet_v1.py
RUNTIME_GIT_PARITY          = PASS
SYSTEMD_TIMER_ADDED         = NO
SPOT_TIMER_COUNT            = 12

CANONICAL_BEHAVIOR_CHANGE   = NO
READY_MUTATION              = NO
STRATEGY_MUTATION           = NO
PROFILE_MUTATION            = NO
ENTRY_MUTATION              = NO
QUALIFICATION_MUTATION      = NO
TARGET_MUTATION             = NO
P2_FROZEN_ARTIFACT_MUTATION = NO
P2_OUTCOME_READ             = NO
LIVE_ORDER_MUTATION         = NO
BE_AUTHORITY_MUTATION       = NO

PACKET_IS_REPRODUCIBLE      = PASS
DECISION_OUTCOME_LEAKAGE    = 0
```

V1 is an on-demand read-only exporter. Decision and monitoring namespaces are
physically separated; missing optional telemetry remains explicit
`null/NOT_AVAILABLE`. No new Binance fetch, service or timer is introduced.

Detailed closeout: `docs/releases/SOP_ANALYSIS_PACKET_V1.md`.

## P0 Runtime Component Consolidation V1

```text
RELEASE                    = P0_RUNTIME_COMPONENT_CONSOLIDATION_V1
FINAL_STATUS               = PASS_P0_RUNTIME_CONSOLIDATION
P0_PLAN_MERGE_SHA          = d303a356996d9a13fb0c88b2e1b869de3f678bbe

SPOT_TIMER_COUNT_BEFORE    = 21
SPOT_TIMER_COUNT_AFTER     = 12
RETIRED_TIMER_COUNT        = 9
KEEP_TIMER_COUNT           = 12

CANONICAL_OWNER_CHANGED    = NO
STRATEGY_LOGIC_CHANGED     = NO
PROFILE_LOGIC_CHANGED      = NO
ENTRY_LOGIC_CHANGED        = NO
READY_LOGIC_CHANGED        = NO
TELEGRAM_LOGIC_CHANGED     = NO
P2_FROZEN_COHORT_MUTATED   = NO

LIVE_TRADING               = FALSE
BLOCK_LIVE_ORDER           = TRUE
ORPHAN_TIMER_COUNT         = 0
DUPLICATE_AUTHORITY_COUNT  = 0
GIT_RUNTIME_PARITY         = PASS
```

P0 retired only superseded/orphan research scheduling. Unit definitions, source, historical evidence, state and ledgers were preserved. Runtime receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/p0_runtime_component_consolidation_v1/runtime_receipt.json`

Detailed closeout: `docs/releases/P0_RUNTIME_COMPONENT_CONSOLIDATION_V1.md`.

## G0 Canonical Governance V1

```text
RELEASE                  = G0_CANONICAL_GOVERNANCE_V1
FINAL_STATUS             = PASS_G0_COMPLETE
IMPLEMENTATION_PR        = 131
IMPLEMENTATION_MERGE_SHA = 908271ffc9d8723381871316243a4afa2cdebf15
CANONICAL_GOVERNANCE_CI  = PASS
DOCUMENTATION_SYNC_CI    = PASS

CHANGE_TYPE               = DOCUMENTATION_GOVERNANCE
TRADING_BEHAVIOR_CHANGE   = NO
STRATEGY_CHANGE           = NO
READY_CHANGE              = NO
TELEGRAM_BEHAVIOR_CHANGE  = NO
PAPER_EXECUTION_CHANGE    = NO
LIVE_ORDER_CHANGE         = NO
BE_AUTHORITY_CHANGE       = NO
COHORT_RESET              = NO
RUNTIME_DEPLOY_REQUIRED   = NO
RUNTIME_G0_MUTATION       = NONE
```

## Deployment semantics

A future runtime-affecting release must record:

```text
REVIEWED_GIT_SHA
DEPLOYED_GIT_SHA
RUNTIME_HASH_PARITY
DEPLOYMENT_RECEIPT
ROLLBACK_TARGET
COHORT/WATERMARK IMPACT
```

Never infer deployment from repository HEAD.

## History

Chronology remains in `CHANGELOG.md` and feature/release documents. Pre-G0 top-level history is preserved in Git and indexed by `docs/archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md`.
