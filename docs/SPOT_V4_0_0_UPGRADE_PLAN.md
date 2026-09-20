## 2026-09-20 — Planner Refresh origin observability hardening

```text
STATUS = IMPLEMENTATION_READY
SCOPE = MUTABLE_REFRESH_SUMMARY_ONLY
IMMUTABLE_PLAN_BYTE_PARITY = 39/39 PASS
ENTRY_POLICY_CHANGE = NO
P4_ADMISSION_CHANGE = NO
RUNTIME_TARGET = EXISTING_PLANNER_REFRESH_V1_2_OBSERVER
NEW_SERVICE = NO
NEW_TIMER = NO
NEW_SHADOW = NO
```

This repair must be deployed from merged-main bytes and verified on a natural
or controlled observer cycle before anti-chase research consumes the new
planner-entry chase metric.
## 2026-09-20 — Track D closed at partial 48h maturity

```text
TRACK_D = COMPLETE_PARTIAL_48H_MATURITY
PLANNER_ADMISSIBLE = 10
WINNER_CONTROLS = 4
EXECUTION_REPAIR_CANDIDATES = 1
UNRESOLVED_STOP_ROWS = 4
AMBIGUOUS = 1
COMPLETE_STOP_48H_WINDOWS = 0
DIRECTION_FAILURE_CANDIDATES = 0
EARLY_SETUP_V1_1_BACKFILL = NO
PRODUCTION_REPAIR = NO
RUNTIME_DEPLOY = NO
```

Future maturation of the four unresolved rows must use the already-frozen 48h
policy unchanged.
## 2026-09-20 — Track D preregistration

```text
TRACK_D_STATUS = PREREGISTERED_POST_STOP_RECOVERY_NOT_OPENED
EPLR_COHORT = 10
POST_STOP_WINDOW = 48H
RECOVERY_FLOOR = 2%
DIRECTION_FAILURE_EARLY_DECLARATION = FORBIDDEN
EARLY_SETUP_V1_1_BACKFILL = NO
PRODUCTION_REPAIR = NO
```

## 2026-09-20 — Track C closed

```text
TRACK_C = COMPLETE_EXACT_EPLR_BRIDGE_PASS
EPLR_COVERAGE = 37/37
24H_COMPLETE = 26
24H_OPEN = 11
PLANNER_ADMISSIBLE = 10
PLANNER_ADMISSIBLE_DECISIVE = 9
PLANNER_ADMISSIBLE_TP1_RATE = 44.444444%
PROMOTION = NO
RUNTIME_MUTATION = NO
NEW_SHADOW = NO
```

The 11 open horizons may mature later only under the already-frozen settlement
contract. They are not a blocker to closing the namespace/identity bridge.
## 2026-09-20 — Track C Strategy Matrix EPLR bridge

```text
TRACK_C_STATUS = PREREGISTERED_MARKET_OUTCOME_NOT_OPENED
EPLR_ROWS = 37
PLANNER_ADMISSIBLE = 10
DIAGNOSTIC_ONLY = 27
SETTLEMENT_INTERVAL = 5M
EVIDENCE_HORIZON = 24H
LEGACY_EPL_NAMESPACE_REUSE = NO
RUNTIME_MUTATION = NO
```

## 2026-09-20 — Track B closed

```text
TRACK_B = COMPLETE_NO_PROFILE_PASS
PREREG_COMMIT = fd61d180c9f2d725b7bb6dea3717571475d392bf
PROFILE_PASS_COUNT = 0
PROFILE_BLOCKER_PROMOTED = 0
P3_RESEARCH_CANDIDATE = NO
P3_IMPLEMENTATION = HOLD
RUNTIME_MUTATION = NO
NEW_SHADOW = NO

NEXT_CONTINUATION_EVIDENCE =
INDEPENDENT_ENTRY_LOCATION_ACCEPTANCE_PROFILE_SAMPLE

PARALLEL_NEXT_TRACK =
STRATEGY_MATRIX_EXACT_EPLR_PLAN_OUTCOME_BRIDGE
```

## 2026-09-20 — Track B Continuation Character Profile V3

```text
TRACK_B_STATUS = PREREGISTERED_OUTCOME_NOT_SCORED
SOURCE = P2_V3_1_FROZEN_FEATURES
CONTINUATION_GENERATIONS = 163
FULL_PLAN_PASS = 139
STRICT_CAUSAL_PROFILE_ELIGIBLE = 77
DEVELOPMENT = 24
HOLDOUT = 53
PRIMARY_SCORABLE_CHARACTER = HTF_SETUP_THEN_LTF_REACCEL
RUNTIME_MUTATION = NO
P3_IMPLEMENTATION = HOLD_PENDING_FROZEN_OUTCOME_SCORE
```

## 2026-09-20 — Macro target tick ceiling deployment closeout

```text
MACRO_TARGET_TICK_CEILING_V1 = DEPLOYED
CODE_MERGE_SHA               = 80aef864256ddc87399c9ff0414669d1d7ca4a28
RUNTIME_HASH_PARITY          = PASS
NATURAL_CYCLE                = PASS
SERVICE_RESTART              = NO
HISTORICAL_SIGNAL_REWRITE    = NO

NEXT_TRACK_B = CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3
NEXT_TRACK_C = STRATEGY_MATRIX_EXACT_EPLR_PLAN_OUTCOME_BRIDGE
```

## 2026-09-20 — Macro target tick-floor repair

```text
V3_2_MACRO_TARGET_DEFECT       = 206/209
ROOT_CAUSE_DECOMPOSED          = YES

POLICY_1_0_LEGACY             = 43
POLICY_2_0_TRANSITIONAL        = 3
POLICY_2_1_TICK_FLOOR_DEFECT  = 160

POLICY_2_1_RAW_PASS            = 163/163
POLICY_2_1_MIN_CEIL_PASS       = 163/163
ENTRY_UNCHANGED                = 163/163
STOP_UNCHANGED                 = 163/163

FUTURE_STRATEGY_VERSION        = 1.2.1-paper
HISTORICAL_REWRITE             = NO
DEPLOYMENT                     = PENDING_MERGED_MAIN
```

## 2026-09-20 — P2 V3.2 outcome decomposition complete

```text
P2_V3_1_POINT_IN_TIME_FREEZE    = COMPLETE
P2_V3_2_OUTCOME_JOIN            = COMPLETE
FEATURE_RECOMPUTED_AFTER_OUTCOME = NO

OWNER_PLAN_ROWS                  = 409
GOOD                             = 39
TARGET_GEOMETRY_DEFECT           = 230
ENTRY_GEOMETRY_DEFECT_CANDIDATE  = 7
UNRESOLVED                       = 133
PROFILE_BLOCKER                  = 0

NEXT_TRACK_A = MACRO_TARGET_GEOMETRY_RECONCILIATION
NEXT_TRACK_B = CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3
NEXT_TRACK_C = STRATEGY_MATRIX_EXACT_EPLR_OUTCOME_BRIDGE

P3_IMPLEMENTATION = STOP
```

## 2026-09-20 — P2 V3.1 dataset freeze complete

```text
P2_V3_0_GLOBAL_INVENTORY       = COMPLETE
P2_V3_1_POINT_IN_TIME_FREEZE   = COMPLETE
INDEPENDENCE_UNITS             = 957
OUTCOME_JOINED                 = NO
FILL_PRICE_AS_CAUSAL_FEATURE   = FORBIDDEN

CONTINUATION_PLAN_PASS         = 139/163
MACRO_SCALP_PLAN_PASS          = 3/209
MATRIX_PLANNER_PASS            = 37/37

MATRIX_SOURCE_IN_GIT           = RESTORED_BYTE_IDENTICAL
RUNTIME_DEPLOY                 = NO
P3_IMPLEMENTATION              = STOP

NEXT = P2_V3_2_OWNER_AWARE_OUTCOME_JOIN_AND_FAILURE_DECOMPOSITION
```

## 2026-09-20 — P2 V3 global inventory baseline

```text
P2_V2_PROFILE                   = INVALIDATED
P2_V3_SCOPE                     = ALL CURRENT BS SIGNAL / EVIDENCE OWNERS
CANONICAL_MSP_FULL_PLAN_PASS    = 167/370
CANONICAL_MSP_DEFECT_POOL       = 203
STRATEGY_MATRIX_CELLS           = 14
P3P4_PLAN_PASS                  = 37/37
FINAL_MATRIX_CONTRACT_PASS      = 5/5

NEXT                             = P2_V3_1_MULTI_STRATEGY_POINT_IN_TIME_DATASET_FREEZE
P3_IMPLEMENTATION                = STOP
```

## 2026-09-20 — P2 target geometry correction

```text
P2.1_REPLAY_INTEGRITY       = PASS
P2.2_FORWARD_COHORT         = EVALUATED
OLD_TARGET_SCORING          = INVALID
TARGET_GEOMETRY_CORRECTION  = PASS

P2_PROFILE_CANDIDATE        = INVALIDATED
P3_IMPLEMENTATION           = STOP
NEXT                        = P2_PROFILE_DISCOVERY_V3_FULL_PLAN
```

The former 3/3 historical holdout result is superseded and must not authorize P3.

## 2026-09-18 — P2.2 Independent Evidence Expansion

```text
P2.1_REPLAY_INTEGRITY        = PASS
P2.2_COHORT                  = PREREGISTERED_WAIT_HORIZON
FORWARD_WINDOW               = 2026-09-18 .. 2026-09-19 UTC
EVALUATION_NOT_BEFORE        = 2026-09-20T00:00:00Z
OUTCOME_INSPECTED            = NO
PREVIOUS_INDEPENDENT_ROUTED  = 3
REQUIRED_ADDITIONAL_ROUTED   = 2

P2_STATUS                    = HOLD_SAMPLE
P3_IMPLEMENTATION            = HOLD
```

## 2026-09-18 — P2.1 Replay Integrity Hardening

```text
P2.1_REPLAY_INTEGRITY = PASS
FULL_HORIZON_REQUIRED = YES
CLOSED_CANDLE_GUARD   = YES
P0_V2_SMOKE           = 102/102 PASS
RUNTIME_MUTATION      = NO

P2_STATUS             = HOLD_SAMPLE
P3_IMPLEMENTATION     = HOLD
NEXT_GATE             = P2.2 INDEPENDENT EVIDENCE EXPANSION
```

## 2026-09-18 — P2 independent holdout checkpoint

```text
P2_GENERATOR_RECOVERY          = PASS
DEVELOPMENT_PLAN_PARITY        = 99/99
RESERVED_HOLDOUT               = OPENED_ONCE
HOLDOUT_ROWS                   = 39
PROFILE_ROUTED                 = 3
PROFILE_SUCCESSOR_TP1          = 3/3
POSITIVE_CONTROL_RETENTION     = 2/2
MINIMUM_ROUTED_SAMPLE          = 5
P2_HOLDOUT_STATUS              = HOLD_SAMPLE
P3_IMPLEMENTATION              = HOLD
PRODUCTION_PROMOTION           = NO
NEXT_GATE                      = +2 INDEPENDENT ROUTED PROFILE CASES
```

Do not rerun/redefine the 39-row holdout or lower the frozen N=5 minimum. The
next evidence source must be pre-registered before its profile outcomes are
inspected.

## 2026-09-18 — P2 V2 checkpoint

```text
P2_PROFILE_CHARACTERIZATION_V2 = DEVELOPMENT PASS
P2_RESEARCH_CANDIDATE          = CONFIRMED_HL_BOS_CONTINUATION
PROFILE_SPECIFIC_BLOCKER       = POST_PUMP_RETRACE
GLOBAL_BLOCKER                 = NO
P3_IMPLEMENTATION              = HOLD
NEXT_GATE                      = REPRODUCIBLE_GENERATOR + INDEPENDENT_HOLDOUT
PRODUCTION_PROMOTION           = NO
```

Reserved holdout remains the untouched 2026-09-02..06 current-contract
CONTINUATION_V4 cohort (39 decisive crypto-only rows). It must not be opened
using an approximate archetype generator.

## 2026-09-18 — P2 profile characterization checkpoint

```text
P2_POINT_IN_TIME_PROFILE_CHARACTERIZATION = COMPLETE
P3_CANDIDATE_COUNT                        = 0
P3_PROFILE_ENTRY_IMPLEMENTATION            = HOLD
PRODUCTION_PROMOTION                       = NO
```

Additional causal replay/evidence is required before P3.

## 2026-09-18 — P1 profile discovery checkpoint

```text
FAILURE_DECOMPOSITION_PROFILE_DISCOVERY_V1 = COMPLETE / RESEARCH-ONLY
CURRENT_CONTRACT_ROWS                       = 78
PRODUCTION_PROMOTION                        = NO
NEXT                                        = P2_POINT_IN_TIME_PROFILE_CHARACTERIZATION
```

P1 does not change canonical entry, READY, Telegram, paper/live execution, or BE authority. Future profile work must reconstruct candidate identities from causal point-in-time features before promotion.

## 2026-09-18 — Crypto-Only Scheduler / Fair Admission Boundary V1

- Adds canonical exact-membership crypto-only filtering to the active RC1 scheduler candidate pool **before ranking/max-60 selection** and to Fair Admission Shadow **before current/fair selection**.
- Historical continuation tracker rows and Fair Admission journal/state are retained; no historical evidence is deleted or rewritten.
- The fix closes the `RDDTBUSDT` integrity failure surfaced by Fair Admission Acceptance Evaluator V1 and blocks all current `EXCLUDED_BASE_ASSETS`, not only RDDTB.
- Ranking formula, 60-symbol budget, fairness-slot formula, Strategy Matrix, room/risk, READY, Telegram, paper/live execution and BE authority are unchanged.
- Read-only live-tracker probe: 62 excluded historical tracker symbols, 0 excluded rows after RC1 filtering, 0 after Fair-pool filtering; crypto controls `ONEUSDT` and `ARBUSDT` remain eligible.
- See `docs/SPOT_V4_CRYPTO_ONLY_SCHEDULER_FAIR_BOUNDARY_V1.md`.

## 2026-09-18 — Fair Admission Acceptance Evaluator V1

- Adds research-only `SPOT_V4_FAIR_ADMISSION_ACCEPTANCE_EVALUATOR_V1` over the existing point-in-time Fair Admission shadow and RC1 scheduler ledgers.
- The evaluator is bounded to the first fully clean Crypto-Only V4 autonomous owner cycle (`2026-09-17T02:26:01.912299Z`) and uses the canonical exact-membership `is_excluded_spot_symbol()` classifier.
- It measures same-budget selector parity, fair-vs-current pre-mover coverage, selection lead time, current/watch-rank-2 retention, and projected fair coverage. Outcome fields are evaluation-only and never feed selection.
- Initial dry-run after the crypto-only cut found `RDDTBUSDT` in 68 paired scheduler candidate cycles and in 7 fair-selected cycles; therefore `crypto_only_integrity=FAIL`, `safety_integrity=FAIL`, and promotion remains `HOLD_HUMAN_REVIEW`.
- No scheduler, strategy, READY, Telegram, paper/live execution, or BE authority mutation.
- See `docs/SPOT_V4_FAIR_ADMISSION_ACCEPTANCE_EVALUATOR_V1.md`.

## 2026-09-17 — Generation Episode Scheduler Bridge V1.1 Idempotent Reuse Correction

- Fixes a post-deploy acceptance defect in V1: freshness windows (`<=15m` generation trigger, `<=10m` source price) are now enforced **only when a generation is first frozen**.
- Once an exact generation ID has been frozen, later scheduler cycles reuse the original `first_observed_at + detection_price` even after those freshness windows expire.
- This restores the documented invariant: one immutable scheduler identity per generation across later cycles; no fallback to the old 72h lineage identity.
- New/unseen generations remain fail-closed: pre-watermark, stale trigger, stale/missing source price, corrupt state, and symbol/trigger mismatch are still rejected.
- No historical backfill, entry backdating, scheduler ranking/universe change, READY mutation, Telegram mutation, live order change, or BE authority change.
- Regression adds explicit >15m reuse coverage while retaining stale-first-observation rejection.
- See `docs/SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1.md`.

## 2026-09-17 — Generation Episode Scheduler Bridge V1

- Adds forward-only `SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1` to the existing RC1 scheduler ledger; canonical RC1 universe rows, ranking and qualification are not mutated.
- Solves the semantic mismatch where 72h lineage continuity could keep `first_discovered_at` old while a genuinely new V4 generation appeared, causing research Early Entry to terminally `STALE_SUPPRESSED` the new episode.
- A generation episode is eligible only when its natural incremental-generation `trigger_at` is at/after an immutable deployment watermark and is no older than 15 minutes when first observed. No trigger-time backdating is allowed.
- First scheduler observation freezes one `(first_discovered_at, checkpoint_price)` pair per exact `generation_id`; later cycles reuse the frozen pair, preventing duplicate detections. A different generation ID receives a different episode identity.
- Detection price uses the existing fresh continuation `last_price` only when its source observation is after the generation trigger and no older than 10 minutes. Corrupt/mismatched state fails closed to the original lineage identity.
- State/watermark live under `research/spot_v4_generation_episode_scheduler_bridge_v1/`; no root or systemd path mutation is required.
- Fast-Path carries optional generation episode metadata into its own research state without changing the canonical Early Entry detection-key contract.
- Prospective natural dry-run before deployment: ONE/AVA/SAGA were pre-watermark references, MARSCOIN had no generation checkpoint, overlay count = 0.
- Validation: 32/32 focused+related tests PASS; Forward Latency Fast-Path V1.1 selftest 16 assertions PASS.
- No strategy threshold, room/risk, canonical READY, Telegram presentation, paper/live execution, or BE authority change.
- See `docs/SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1.md`.

## 2026-09-17 — RC1 Active Scheduler Source Parity Restore B0

- Restores the exact active runtime `app/scripts/spot_v4_paper_rearm_rc1.py` into tracked `scripts/spot_v4_paper_rearm_rc1.py` before Generation Episode work.
- Runtime/source SHA256 parity is `128f8346c18eaec0bcd8a98f1a32dce5c99118e2dbea2cea86969019262ef6ac` and both files are 936 lines.
- This is source-control recovery only: **no runtime deploy/mutation** is performed because the restored bytes already run in production/paper runtime.
- The recovered source includes existing scheduler-ledger observability (`scheduler_selection_v1.jsonl`, `_capture_scheduler_point_in_time`, and scheduler observability status) that was absent from current Git main.
- Test parity was also restored: RC1 fixtures now expose the already-active `merge_stage_events` dependency and isolated-import expectations use the current V5 monitoring presentation contract.
- Validation: 23/23 related tests PASS; Forward Latency Fast-Path V1.1 selftest 15 assertions PASS.
- No strategy, qualification, room/risk, READY, Telegram presentation behavior, paper/live order, BE authority, service, timer, cron, or VPS mutation.
- See `docs/SPOT_V4_RC1_ACTIVE_SCHEDULER_SOURCE_PARITY_20260917.md`.

## 2026-09-17 — TLM Equal-Time Provenance Tie Fix V1

- Fixes a serializer ownership tie observed on `TLMUSDT`: when a valid 15M setup BOS and the 5M execution BOS share the exact same timestamp, native provenance now prefers `setup_structure` for the top-level first structural BOS.
- Default serializer semantics remain unchanged for all callers that do not opt into tie preference.
- Frozen legacy signals are not rewritten. Entry Plan Quality V1 may resolve only an exact legacy equal-time tie when the stored 15M setup BOS matches the top-level BOS timestamp, level, and confirmation price; any mismatch remains fail-closed.
- TLM replay after the compatibility resolver: `stored_first_bos_tf=5m`, `effective_first_bos_tf=15m`, `integrity=PASS`, `same_generation_action=BASELINE_PLAN_UNCHANGED`.
- No Strategy Matrix, room/risk, READY, Telegram, paper/live execution, or BE authority change.
- See `docs/SPOT_V4_TLM_PROVENANCE_EQUAL_TIME_TIE_FIX_V1.md`.


## 2026-09-17 — Entry Plan Quality Audit V1

- Added research-only `SPOT_V4_ENTRY_PLAN_QUALITY_AUDIT_V1` and scheduler wrapper V1.6.
- Reuses existing P3 provenance and `smc.py`; pinned Planner V1/V1.1 remain untouched.
- Measures BOS-level retest → existing 5M confirmation evidence versus Planner Refresh V1.2 baseline.
- Never proposes/backdates an entry price. `INSIDE_ACTIVE_RESISTANCE` continues to block the current generation.
- Adds immutable deployment-watermark semantics so pre-cutover AUDIO/SYN remain reference-only.
- Initial natural probe: AUDIO and SYN both show `BOS_RETEST_5M_CONFIRMATION` while baseline is `CURRENT_PRICE`; `N=2`, descriptive only.
- Focused tests 7/7 PASS; related planner/P3/P4 regression 23/23 PASS.
- READY/PAPER/LIVE/Telegram/BE authority unchanged.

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
RESEARCH_SIGNAL_FEED_V2         = SOURCE + CANARY PASS / AUTONOMOUS PUBLISHER REVIEWED
ENTRY_TIMING_FORENSIC           = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1        = HOLD
RC2_MULTI_GENERATION_REPLAY_V2  = HOLD
ANCHORED_INVALIDATION_R1        = HOLD
FULL_PLAN_RECOMPUTE_R2          = HOLD
READY_DIRECTION_QUALITY_V1      = HOLD
EXECUTION_FAILURE_TAXONOMY_V1   = HOLD
FAIR_ADMISSION_SCHEDULER_V1     = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_V3         = ACTIVE SHADOW / RESEARCH
MATRIX_PROMOTION_ARBITRATOR_V1  = DEPLOYED RESEARCH OBSERVER / NO READY AUTHORITY
P3_CAUSAL_PROVENANCE_GATE       = PASS / NATURAL FORWARD ACCEPTED
CRYPTO_ONLY_CONTINUITY_V4       = SOURCE / PRE-DEPLOY DEFENSE-IN-DEPTH
P4_SHADOW_INTAKE_V1             = DEPLOYED / WAIT NATURAL REVIEWABLE EVIDENCE
P4_SWING_TIMING_ADAPTER_V1      = DEPLOYED / WAIT NATURAL REVIEWABLE EVIDENCE
P4_FUNNEL_OBSERVABILITY_V1      = SOURCE / READ-ONLY RESEARCH
P4_ACCEPTANCE_EVALUATOR_V1      = SOURCE / WAIT_SAMPLE / NO AUTO PROMOTION
FINAL_LIVE_PROMOTION            = HOLD
```

The active V4 generation-scoped correction remains the PAPER decision owner. Telegram Monitoring Context V5 is a presentation successor only and does not change that strategy ownership.

### Crypto-only continuity V4

The exact bStocks deny-set is current through Binance's 2026-09-16 `GPROB`/`RDDTB` additions (77 assets). V1–V3 closed Spot ingress, monitoring Telegram, and independent PAPER READY/Telegram boundaries. V4 extends the same canonical exact-membership eligibility into persisted Owner Continuity, Native Signal Union, P3, and Fresh Generation Clearance research. Historical excluded artifacts remain stored but cannot be admitted as active routes. The repair is fail-closed and does not change strategy selection, entry timing, risk, exit policy, canonical READY, BE, or LIVE orders.

Current operational truth is synchronized in:

- `../README.md`
- `../RELEASE_MANIFEST.md`
- `ARCHITECTURE.md`
- `SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`
- `SPOT_V4_RESEARCH_SIGNAL_FEED_V2.md`
- `SPOT_V4_P3_P4_SHADOW_INTAKE_V1.md`
- `SPOT_V4_SWING_TIMING_ADAPTER_V1.md`
- `SPOT_V4_P4_OBSERVABILITY_ACCEPTANCE_V1.md`
- `DOCUMENTATION_SYNC_POLICY.md`

## P4 wait-sample parallel work — observability + acceptance

Natural P4 evidence must continue without threshold changes. While that evidence accumulates, the permitted parallel work is a passive observability/readiness plane:

```text
P2 / P3 / P4 natural pipeline
        │
        ├── SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1
        │      read-only stage + blocker telemetry
        │
        └── SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1
               deduplicated readiness state
```

The descriptive readiness minimum is frozen at:

```text
P4_REVIEWABLE >= 10
UNIQUE_SYMBOLS >= 5
TIMING_PAIR_COMPLETE >= 10
```

This is not a promotion-performance threshold. When it is reached without an explicitly approved versioned promotion policy, the evaluator emits only `REVIEW`. `PROMOTION_CANDIDATE` requires such a policy and still has `automatic_promotion=false`.

Initial runtime read-only evidence on 11 September 2026:

```text
P2_ROUTE=2
P2_BLOCKED=2
P3_PASS=0
P4_REVIEWABLE=0
TIMING_PAIR_COMPLETE=3
ACCEPTANCE_STATUS=WAIT_SAMPLE
```

The current blockers are upstream P2 states, not P4 failure. The observer is forbidden from relaxing them.

Safety invariants for this parallel work:

```text
DECISION_EFFECT=NONE
READY_ALLOWED=false
COHORT_RESET=NO
WATERMARK_RESET=NO
HISTORICAL_BACKFILL=NO
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## Durable Research Feed V2 migration

Research publication is a producer-owned BOTTRADE-SPOT responsibility:

```text
P4F frozen
  -> SPOT_V4_RESEARCH_SIGNAL_ADAPTER_V2
  -> /mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json
  -> BOTTRADE-EXECUTE read-only intake
```

The public contract path is persistent and intentionally outside versioned `/home/coin_screener_v*` runtime directories. BE must not scan P4F, execute BS exporter code, or depend on internal BS module/layout details.

The autonomous publisher is a separate BS-owned runtime component: `spot-v4-research-feed-v2.timer` drives a network-isolated oneshot service approximately once per minute. Publisher code/config are deployed under `/mnt/spot/research/publisher`; the configured P4F source path is stored in producer-owned `source.env`. Therefore a future BS runtime-directory migration updates BS publisher configuration only and does not alter the BE contract path.

Cross-service filesystem access is producer-managed and least-privilege: the deploy harness grants only `u:bottrade-execute:--x` on `/mnt/spot`. This enables traversal to the stable contract while preserving the private parent directory and introduces no BE write permission. The ACL must be reasserted by future publisher deployments and recorded in the deployment receipt so contract reachability remains auditable.

Publisher activation is accepted only when two consecutive autonomous cycles regenerate the stable feed with valid V2 model/schema/provenance, the fixed cutover, deterministic identity, and no post-entry leakage. Failure of the publisher must not stop canonical BS strategy/READY/Telegram runtime; it instead produces a stale/missing research data-plane condition for the downstream fail-closed consumer.

The forward cutover remains immutable at `2026-09-09T05:52:09.803520Z`. The migration canary found four post-cutover durable signals and excluded 152 historical rows with zero adapter rejection. No order, fill, canonical candidate, or Live/Futures authority is introduced.

For a future incompatible change, BS must dual-publish the old and new major contracts first; BE adds compatibility second; consumer switching occurs only after canary/health acceptance; the old contract retires last. An incompatible in-place V2 change is forbidden.

## Strategy Matrix partial-promotion program — P1 through P9

This is a distinct gated program inside the wider V4 upgrade plan. Its P-numbers do not replace the historical section numbering below.

```text
P1 Promotion Registry                    = PASS
P2 Strategy Arbitrator                   = PASS / LOGIC + RUNTIME
P2.1 Git ↔ runtime parity                = PASS
P2.2 autonomous observer                 = PASS
P2.3 deployment receipt                  = PASS
P2.4 PR / merge main                     = PASS
P3 Causal Provenance Gate                = PASS / NATURAL FORWARD ACCEPTED
P4 15M/1H Entry Timing + Entry Planner   = DEPLOYED SHADOW INTAKE + SWING ADAPTER / WAIT NATURAL REVIEWABLE
P4A Funnel Observability                 = SOURCE / READ-ONLY
P4B Acceptance Evaluator                 = SOURCE / WAIT_SAMPLE / NO AUTO PROMOTION
P5 Rise Profile mapping                  = PENDING / BLOCKED ON P4 EVIDENCE
P6 Final Qualification                   = PENDING
P7 Profile-Specific Exit                 = PENDING
P8 Paired PROD Shadow                    = PENDING
P9 Partial PROD Cutover                  = HOLD / REQUIRES EXPLICIT ACCEPTANCE
```

P1/P2 are intentionally limited to research routing metadata. `PROMOTION_CANDIDATE` does not mean canonical READY. The current arbitrator remains `EXECUTION_EFFECT=NONE`, `READY_ALLOWED=false`, and fails closed on lane/family/unknown-cell conflicts.

P3 Natural Forward Acceptance passed on a native schema-1.1 `RPLUSDT` sample with no historical reconstruction or outcome selection. P3 output grants only `p4_shadow_eligible`; it does not create READY.

### P4 thin shadow-intake contract

P4 already has existing Entry Timing Paired Shadow V1 and Entry Planner Persistent Episode Shadow V1.1 collectors/cohorts. The accepted design therefore uses `SPOT_V4_P3_P4_SHADOW_INTAKE_V1` between P3 and those existing shadows:

```text
P3 eligible route
  -> exact planner join: detection_id + primary_cell
  -> FAST/MEDIUM: signal_id + detection_id + symbol + lane + provenance_sha256
  -> SWING: dedicated SWING timing adapter exact identity/provenance join
  -> P4_SHADOW_INTAKE_REVIEWABLE or bounded WAIT state
```

The bridge never writes to the existing planner/timing roots. Existing cohort and forward watermarks remain unchanged. It does not fetch market data or reconstruct missing structure.

FAST/MEDIUM retain:

```text
15M structure owner
+ 5M execution refinement
+ 1H context non-blocking
```

### P4 SWING Timing Adapter V1

Runtime audit found 51 existing SWING plan attempts, while native `structure_provenance` currently exposes 5M/15M structural channels rather than native 1H/4H CHoCH/BOS channels. The correct V1 behavior is therefore conservative:

```text
P2/P3 accepted SWING route
        ↓
point-in-time 1H/4H context only
(no synthetic HTF structure)
        ↓
native closed 15M CHoCH → BOS
        ↓
native 5M or 15M trigger >= 15M BOS
        ↓
SWING_TIMING_ENTRY_WINDOW_OPEN
        ↓
existing Entry Planner evidence gate
        ↓
P4_SHADOW_INTAKE_REVIEWABLE
```

The HTF context is frozen upstream and must be causally available before detection/decision. V1 uses 1H/4H coin return, relative strength versus BTC, macro regime and BTC stress as context only. It does not label those fields as HTF structure.

The adapter requires native provenance schema `1.1.0`, exact detection/signal/symbol/cell identity, exact provenance SHA-256, no historical reconstruction, no outcome feedback, and no market fetch. Missing or non-causal evidence stays in a bounded WAIT state. Contract violations fail closed.

The adapter cannot bypass missing invalidation/target evidence in the existing Entry Planner and does not consume Rise Profile; P5 remains a separate stage.

Current deployment evidence:

```text
SWING_PLAN_ATTEMPTS_AUDITED=51
TARGETED_PREMERGE_TESTS=23_PASS
GIT_RUNTIME_SOURCE_PARITY=PASS
AUTONOMOUS_CYCLE=PASS
COHORT_RESET=NO
WATERMARK_RESET=NO
READY_ALLOWED=false
LIVE_ORDER_CHANGE=NO
STATE=WAIT_NATURAL_P4_SAMPLE
```

P4 remains non-canonical until natural reviewable samples are collected and reviewed. P5–P8 remain non-canonical evidence stages. P9 is not automatic and requires a separate explicit controlled cutover decision.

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

Current PAPER semantics retain:

- stable `lineage_id`;
- stable `generation_id`;
- independent `plan_snapshot_id`;
- blockers scoped to one generation;
- fresh-generation rearm;
- fresh base/higher-low continuation acceptance;
- EMA13 hold where required;
- fresh room recomputation preserving the 4% minimum;
- current risk/stop, SMC, freshness, CVD and anti-chase validation.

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

### Problem addressed

`PEMANTAUAN AWAL` already displayed detection price, latest price and move, but did not explicitly show when the detection price was recorded. That made it difficult to distinguish early discovery from delayed Telegram delivery or later observation.

The prior presentation also lacked compact opportunity age and causal structure timestamps in the user-facing monitoring topic.

### V5 repair

V5 adds, presentation-only:

```text
DETECTION
  checkpoint_price
  first_discovered_at / checkpoint_at

CURRENT
  last_price
  last_forward_return_pct
  last_observed_at
  opportunity age

SETUP CONTEXT
  presentation lifecycle
  lane / strategy / profile when present
  CHoCH/BOS/trigger TF + time when present
  human-readable waiting reason
```

Missing structure provenance is explicitly rendered:

```text
Struktur causal: BELUM TERSEDIA
```

The presentation layer is not allowed to infer CHoCH/BOS from a generic structure score.

### READY preservation

`🔥 SIAP ENTRY` continues through the existing canonical READY formatter. V5 does not change:

- READY eligibility;
- entry zone;
- invalidation/SL;
- TP ladder;
- risk;
- R:R;
- trigger ownership;
- paper lifecycle;
- settlement.

### Safety declaration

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

### Deployment gate

V5 may be activated only after:

1. targeted V5 tests PASS;
2. existing Telegram regressions PASS;
3. documentation sync PASS;
4. exact reviewed Git SHA is frozen;
5. runtime hash parity PASS;
6. Telegram presentation probe PASS;
7. deployment receipt is retained;
8. strategy cohort remains unchanged.

## P2 — Entry timing research

Entry-timing research remains separate from V5 presentation:

```text
RC1_ENTRY_TIMING_FORENSIC          = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1           = HOLD
RC2_MULTI_GENERATION_REPLAY_V2     = HOLD
```

Lower-timeframe timing evidence does not become active simply because Telegram now exposes more timing context. P4 partial-promotion intake described above remains shadow-only and does not change this historical research boundary.

## P3 — Invalidation / plan geometry research

```text
GENERATION_ANCHORED_INVALIDATION_R1 = HOLD
FULL_PLAN_RECOMPUTE_R2              = HOLD
```

Stop widening or full-plan recomputation is not promoted by V5 or by the P4 shadow intake.

## P4 — Direction / execution taxonomy research

```text
READY_DIRECTION_QUALITY_V1    = HOLD
EXECUTION_FAILURE_TAXONOMY_V1 = HOLD
```

No candidate direction filter is promoted by V5 or by the partial-promotion P4 intake.

## P5 — Admission / maturation research

```text
ADMISSION_LATENCY_FORENSIC_V1 = COMPLETE / BOTTLENECK CONFIRMED
FAIR_ADMISSION_SCHEDULER_V1   = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_V3       = ACTIVE SHADOW / RESEARCH
```

The fair-admission scheduler and dynamic-higher-low/final-trigger forensics remain research-only. Telegram monitoring context and P4 intake do not change their promotion state.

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

The stable V2 research contract is the only supported cross-repo research publication boundary. BE consumes it read-only; it does not own producer parsing.

## Current PAPER acceptance discipline

1. freeze evidence;
2. diagnose the exact defect;
3. preserve correct behavior as explicit controls;
4. reject non-discriminative rules;
5. keep presentation, admission, direction, timing and exit research separate;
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

Every material strategy/rearm/target/lifecycle/version/presentation/scheduler/contract change must update this document plus `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, `ARCHITECTURE.md`, and affected domain documentation in the same branch/PR.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).

## Research Settlement Feed V1 migration gate

`SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1` is the required producer contract before BE may advance `settled_trade_count` for Research Feed V2 cohorts. BS publishes bounded post-entry evidence separately from the causal pre-entry feed.

Migration order is fixed: BS source/tests/docs -> exact-SHA publisher canary -> autonomous stable contract -> BE read-only settlement consumer -> copy-DB canary -> research-only production ingestion. BE must never replace this with direct parsing of `paper/frozen` or `paper/settlements`. Promotion thresholds remain unchanged, and Live/Futures/order planes remain blocked.


## SPOT V4 Telegram Initial Detection V1 — 2026-09-11

`SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1` adds an auxiliary `🔎 DETEKSI AWAL` observability topic sourced from the immutable forward high-mover tracker. It uses `symbol + episode_id` durable deduplication, first-activation `BOOTSTRAP_NO_BACKFILL`, and at-most-one provider attempt per episode to prevent Telegram spam. It is polled independently by the existing RC1.1 cadence and does not replace or mutate `🚀 PEMANTAUAN AWAL`, canonical `🔥 SIAP ENTRY`, discovery, strategy, risk, room, SMC, anti-chase, settlement, or Live-order policy. Full contract: `docs/SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1.md`.


### INITIAL_DETECTION_ACTIVE_CANARY_HOOK_V1 — 2026-09-11

The live RC1.1 cron enters through `spot_v4_paper_rearm_rc1_1_canary_v1.py`, which calls `RC11.BASE.main()` directly. The initial-detection notifier is therefore invoked explicitly and fail-open from that active wrapper before the existing paper-owner cycle. This is an observability routing correction only: `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`. Anti-spam remains `BOOTSTRAP_NO_BACKFILL` plus at-most-one provider attempt per `symbol + episode_id`.


### INITIAL_DETECTION_DECIMAL_PRICE_V1 — 2026-09-11

`🔎 DETEKSI AWAL` now renders immutable `checkpoint_price` as plain fixed-point decimal text and never scientific notation. Micro-priced symbols such as PEPE/SHIB therefore display `0.00000334` / `0.0000051` instead of `3.34e-06` / `5.1e-06`. The formatter change is presentation-only: `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `ANTI_SPAM_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_LATENCY_STRUCTURE_V1 — 2026-09-12

Initial detection delivery now prioritizes fresh episodes, defaults to 15 sends/cycle, and suppresses never-sent episodes older than 900s instead of emitting hours-late alerts. A separate internal causal 15m snapshot is recorded per `symbol+episode_id` using Binance Spot klines strictly closed before `first_discovered_at`, with existing `screener_v33.smc` owning pivot/CHoCH/BOS semantics. Historical Telegram messages are not backfilled. `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_ELLIOTT_WAVE_PROFILE_V1 — 2026-09-12

Spot V4 initial-detection research snapshots now include a deterministic, research-only Elliott-style state machine over causal closed 15M candles: `EW_PRE_RECLAIM`, `EW_W1_RECLAIM`, `EW_W2_FIB_0383`, `EW_W2_FIB_0500`, `EW_W2_DEEP`, `EW_W3_CANDIDATE`, `EW_INVALID`, and `EW_NO_SETUP`. The model anchors Wave-1 from the latest causal LL through the prior-LH reclaim and measures Wave-2 retracement from that LL to the post-reclaim impulse high. Fib 0.383/0.500 and early-structure profile tags are observability/replay metadata only. `DISCOVERY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `ENTRY_PLANNER_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `RISK_CHANGE=NO`, `ROOM_CHANGE=NO`, `TELEGRAM_FORMAT_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_PRICE_TIME_PROVENANCE_V1 — 2026-09-12

`DETEKSI AWAL` now uses an immutable price-time pair frozen in the exact first-discovery cycle: `first_discovered_at + first_discovered_price + first_discovered_change_24h_pct`. `checkpoint_price` remains a forward-audit checkpoint fact and is no longer presented as detection-time price. This fixes candle/provenance mismatch without changing discovery, strategy, Entry Planner, READY, risk, room, Telegram routing, or live-order behavior. See `docs/SPOT_V4_INITIAL_DETECTION_PRICE_TIME_PROVENANCE_V1.md`.


### SPOT_V4_FINAL_SIGNAL_TELEGRAM_DRYRUN_V1\n\nC/D scaffolding may run while natural P4 evidence accumulates, but cannot advance canonical phases. Promotion sequence is unchanged: natural P4 evidence and review first; P8/P12/P14 require separate evidence gates before canonical P13/cutover. Dry-run output is presentation evidence only.

## 2026-09-12 — MTF Early-W3 Telegram V1

- Promoted the research MTF Early-W3 profile into Telegram **observability only** while forward evidence continues to accumulate.
- The existing canonical `DETEKSI AWAL` notifier runs first; the MTF scanner is launched afterward as a detached, flock-protected child, so canonical detection/READY latency is not increased.
- 15M is primary, 30M is derived locally as secondary context; first eligible states include W1 reclaim, W2 Fib 0.383-0.5, 15M refinement and W3 candidate.
- Pattern alerts reuse the `🔎 DETEKSI AWAL` topic but are explicitly labelled `POLA MTF` and `Belum signal entry`.
- Alert price and timestamp come from the same last closed 15M candle.
- Forward state records progression, MFE/MAE, +4/+8/+12/+20 timing, invalidation and 24h maturity.
- `ENTRY_AUTHORITY=NO`, `READY_MUTATION=NO`, `STRATEGY_MUTATION=NO`, `RISK/ROOM_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.

## 2026-09-12 — MTF Early-W3 Fast Cadence V1

- Reduced MTF pattern-observer revisit latency without adding work to canonical `DETEKSI AWAL` or READY.
- The existing five-minute paper-owner launch now starts a detached cadence runner that performs up to five target-60-second MTF cycles while holding the same non-blocking observer flock.
- Each cycle prefetches the exact V1-selected universe with a bounded thread pool (`6` workers default, hard cap `8`) and then executes the unchanged V1 state/dedupe/Telegram logic from the in-memory frame cache.
- Scan batch defaults to `100` symbols (current V1 hard cap). With the observed ~153 undiscovered symbols, a complete universe is covered within approximately two target one-minute cycles rather than 10–15 minutes under the old 60-symbol/five-minute schedule.
- Binance Spot klines cost 2 request weight each. A 100-symbol pass uses about 200 request weight, bounded well below the current 6000/minute Spot request-weight limit before other application traffic.
- One-time no-backfill bootstrap, setup identity, six-hour symbol cooldown, synchronized candle price/time, and forward evidence collection are unchanged.
- `CANONICAL_DETEKSI_AWAL_DELAY_DEPENDENCY=NO`, `READY_DELAY_DEPENDENCY=NO`, `ENTRY_AUTHORITY=NO`, `READY_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`.

## MTF Lifecycle Telegram V2 — existing topics only

Spot V4 MTF observability now follows `DETEKSI AWAL -> PEMANTAUAN -> canonical SIAP ENTRY` without creating Telegram topics. DETECTION uses the existing DETEKSI AWAL route; MONITORING and research ENTRY_CANDIDATE use the existing PEMANTAUAN AWAL route; the existing SIAP ENTRY topic remains canonical READY-only. V2 evidence is isolated with `lifecycle_version=MTF_LIFECYCLE_V2` in separate V2 state/journal files. Same-setup destructive regression after W1/W2 is terminal V2 invalidation rather than silently reverting to an earlier stage. No READY, strategy, risk, room, or live-order policy is changed. See `docs/SPOT_V4_MTF_LIFECYCLE_TELEGRAM_V2.md`.


## MTF Lifecycle V2 state metadata persistence fix

V2 explicit model/schema metadata is now preserved by the shared atomic JSON writer; V1 defaults remain unchanged when metadata is absent. No Telegram routing, READY authority, risk, room, strategy, or live-order behavior changes.

## MTF Lifecycle V2 bootstrap no-backfill correction

Bootstrap-baseline setups no longer emit the same or lower lifecycle stage after bootstrap completes. They become Telegram-eligible only after a genuinely higher post-cutover stage appears. This fixes baseline leakage observed during root bootstrap validation. Routing remains on existing topics only; SIAP ENTRY remains canonical READY only. No strategy, READY, risk, room, or live-order mutation.

## P2/P3 repair checkpoint — 2026-09-12

Before any P5/Rise Profile promotion work, complete P2/P3 in this order:

1. keep Strategy Matrix promotion metadata frozen;
2. activate Arbitrator V2 only for explicitly compatible promotable overlaps;
3. record an explicit forward activation watermark;
4. register only owners first observed after that watermark;
5. admit only post-registration closed 15M CHoCH -> closed 15M BOS -> native 5M refinement;
6. freeze immutable owner-bound research provenance;
7. pass the existing P3 model contract through V1.1 compatibility;
8. feed only exact P3 PASS routes to the existing P4 shadow path;
9. keep P4 review thresholds/cohorts unchanged;
10. require exact merged Git SHA, targeted tests, zero novel regression failures versus normalized current main, runtime hash parity, scheduler evidence and deployment receipt before calling the repair operational.

No historical backfill, outcome-aware owner scoring, Pullback promotion-for-throughput, READY mutation, PAPER execution mutation, Telegram mutation or LIVE order change is permitted.

## P2/P3 controlled deployment verification — 2026-09-12

Controlled research deployment completed with exact merged Git SHA `f303e5900b552d9ff94ef5e3babc58c76fe538e4` and forward activation watermark `2026-09-12T09:03:28Z`. Runtime Git-blob parity passed for Arbitrator V2, owner-native provenance V1/V1.1, P3 V1/V1.1, and structure provenance. Targeted P2/P3 tests were 22/22 PASS; differential regression introduced zero novel failures versus normalized current `main`; Documentation Sync passed.

Autonomous runtime evidence after cutover: P2 V2 integrity PASS, owner-native provenance fetch errors 0 with historical backfill disabled, P3 V1.1 source integrity PASS with explicit V2 compatibility, and P3→P4 intake integrity PASS without cohort or watermark reset. At verification time `route_count=0` was the correct fail-closed state because no new Strategy Matrix route had appeared after the activation watermark; no historical route was reconstructed to manufacture throughput.

Safety remains `EXECUTION_EFFECT=NONE`, `READY_ALLOWED=false`, `PROMOTION_REGISTRY_MUTATION=NO`, `PAPER_EXECUTION_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, and `LIVE_ORDER_CHANGE=NO`.

Runtime receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P2_P3_NATIVE_PROVENANCE_REPAIR-20260912T091442Z/deploy.receipt.txt`
Runtime manifest: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P2_P3_NATIVE_PROVENANCE_REPAIR-20260912T091442Z/manifest.json`


### MTF_ENTRY_REQUALIFICATION_BRIDGE_V1

Spot V4 accepts active MTF_LIFECYCLE_V2 ENTRY_CANDIDATE evidence as bounded discovery and causal trigger requalification for the existing V4 shadow planner. It does not promote W3 directly to READY. Persistent acceptance, room >= 4%, support maturity, risk geometry, stop safety, SMC, data freshness, and anti-chase remain authoritative. Existing Telegram topics are unchanged: research stays in PEMANTAUAN and only the existing READY/paper path may emit SIAP ENTRY. No live-order capability is added.

### MTF_ENTRY_REQUALIFICATION_BRIDGE_V1_DEPLOYED

Controlled deployment of `SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1` is verified at feature merge `73bbcb308595f21751a300a3b2c96a80fd172784`. Exact runtime Git-object parity passed for bridge blob `15329b6cc5010a3ae0d06da20be9ed4c0a642257` and live-rearm blob `b99de69f53299c7f10a765cd95d5d7cc75778ed3`. Autonomous owner evidence at `2026-09-12T22:45:09.708687+00:00` recorded 3 active MTF ENTRY_CANDIDATE inputs, 3 bounded-universe additions, zero runtime/frame errors, and `LIVE_ORDER_CHANGE=NO`. Trigger requalification and READY qualification were both zero in that cycle; this is an observed cohort result, not a deployment failure. The bridge remains `TRIGGER_REQUALIFICATION_ONLY`: no direct W3-to-READY, no room/risk/support/SMC/anti-chase/persistent-acceptance relaxation. Full receipt and interpretation are in `docs/SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1_DEPLOYMENT.md`.

### TARGET_AWARE_ROOM_SHADOW_V1

Target-aware room research V1 compares the active fixed 4% CONTINUATION_V4 room gate with a structural-risk-normalized rule that requires finite resistance room to support the existing minimum 2R. It is shadow-only: MIN_ROOM_PCT=4.0 and PUMP_TP1_MIN_PCT=4.0 remain production invariants; READY/risk/SMC/anti-chase/Telegram/live orders are unchanged. See docs/SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1.md.

### TARGET_AWARE_ROOM_SHADOW_V1_DEPLOYED

Research-only target-aware room shadow V1 deployed from merge 128fd5966a24b39c9d8d9e47a17ce09d5bfad66e with Git/runtime blob parity 01d1cac179b08d3840a3fd939811ba1283cfe4ea. Initial pre-READY comparison: 1831 evaluated, 1503 valid geometry, PASS_BOTH=214, BLOCK_BOTH=1247, WOULD_RESCUE_FIXED4=31, WOULD_REJECT_FIXED4=11. Production MIN_ROOM_PCT=4.0 and PUMP_TP1_MIN_PCT=4.0 remain unchanged. See docs/SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1_DEPLOYMENT.md.

### MTF_TARGET_AWARE_ENTRY_GEOMETRY_V1

MTF_LIFECYCLE_V2 ENTRY_CANDIDATE now uses coherent target-aware geometry: TP1 edge equals structural risk × 2R and finite resistance room must cover that TP1 edge. The change is MTF-only; legacy/non-MTF fixed-4% behavior remains unchanged. Persistent acceptance, support maturity, mode risk cap, stop safety, SMC, freshness, anti-chase, canonical READY ownership and live-order hard blocks remain authoritative. See docs/SPOT_V4_MTF_TARGET_AWARE_ENTRY_GEOMETRY_V1.md.

### MTF_TARGET_AWARE_READY_RECOMPUTE_V1

After MTF target-aware TP1/room geometry is recomputed, the bridge now recomputes the existing shadow `strategy_ready_executable_shadow` bit when the resulting research plan is `COUNTERFACTUAL_READY` and trigger validity is present. This closes the stale pre-bridge strategy-ready state without bypassing `SPOT_V4_GENERATION_REARM_V2`; persistent acceptance, support maturity, risk/SL, SMC, freshness, anti-chase and canonical READY remain final gates. No direct MTF-to-READY or live-order authority is introduced.

<!-- SPOT_V4_FASTPATH_V13_TERMINAL_CONSUMED_20260913 -->
## Spot V4 Fast-Path V1.3 — terminal-consumed retry semantics (2026-09-13)

Fast-Path V1.3 adopts the idempotent consumed-detection lifecycle pattern verified in the active `Shingiwoo/bottradefuture` runtime. Deterministic canonical Early Entry outcomes `BOOTSTRAP_SUPPRESSED` and `STALE_SUPPRESSED` are terminal-consumed in Fast-Path research state so later scheduler snapshots do not retrigger the same detection. `REGISTRATION_ERROR`, unknown/missing Early status, and a detection with an existing canonical registration remain retryable/fail-open.

The existing V1.2 coordinator runner, immutable activation watermark `2026-09-12T22:25:50Z`, Strategy Matrix/P2 registry, native 15M CHoCH→BOS provenance rules, P3/P4 policy, READY authority, Paper execution, Telegram behavior, and LIVE block are unchanged. No second timer or strategy shadow is added; reconciliation runs as a second command in the existing Fast-Path oneshot service.

Natural V1.2 evidence before this repair: `IDUSDT / DET-f2f188f9ab0d8d2439af80c2` published with `158.510314s` discovery→scheduler lag, registered canonically, and completed P2/Owner/P3 using the protected-regular-safe shared lock path. The retry-state defect was isolated to `IOTXUSDT / DET-97ee7d027d493bbcf6d47fa6`, whose canonical Early index had already frozen `STALE_SUPPRESSED` but which reappeared when scheduler `observed_at` changed.

Safety: `HISTORICAL_BACKFILL=NO`, `SELECTION_USES_OUTCOME=NO`, `PROMOTION_REGISTRY_MUTATION=NO`, `P3_CAUSAL_RULE_CHANGE=NO`, `READY_MUTATION=NO`, `PAPER_EXECUTION_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `EXECUTION_EFFECT=NONE`.


## 2026-09-13 — Incremental Owner MTF Requalification Parity Repair

Status remains `HOLD / NOT PROMOTED` until controlled PAPER deployment. The active `FULL_SELECTED_UNIVERSE` incremental owner was processing fresh post-terminal generations without invoking the MTF ENTRY_CANDIDATE requalification bridge that already exists in the legacy rearm path. The repair wires that same bridge into owner evaluation before `SPOT_V4_GENERATION_REARM_V2`.

Promotion criteria for this repair are operational, not performance claims:

1. targeted and owner regressions PASS;
2. documentation sync PASS;
3. exact source SHA committed/reviewed;
4. frozen runtime deploys the exact SHA with hash parity;
5. autonomous owner cycle reports bridge telemetry without interceptor errors;
6. no change to one-symbol/one-owner, support maturity, risk/SL, SMC, freshness, CVD or anti-chase;
7. `LIVE_ORDER_CHANGE=NO`.

LSK is retained as a golden false-negative regression because its original generation terminalized and later fresh generations existed; future prices are not inputs to the repair logic. See `SPOT_V4_POST_TERMINAL_INCREMENTAL_OWNER_MTF_BRIDGE_V1.md`.
## 2026-09-14 — Macro Scalp Qualification + Invalidation V2

Status: `HOLD / NOT PROMOTED`. `MACRO_SCALP_V1` candidate policy is repaired so CURRENT_PRICE READY requires causal 15m setup CHoCH→BOS, mature support, and risk measured against the setup BOS thesis anchor rather than a tighter micro execution stop. CTSI and LSK are frozen regression fixtures. Existing 2% Macro Scalp risk cap, dynamic room model, Continuation V4 behavior and live-order block remain unchanged. Targeted tests: 28/28 PASS; broader related regression: 77/77 PASS. See `docs/SPOT_V4_MACRO_SCALP_QUALIFICATION_INVALIDATION_V2.md`.\n\n<!-- SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1_20260914 -->
## Wave1 Canonical Qualification V1

Wave1 closes the bounded P12/P13 gap for `FAST_MOMENTUM` and `MEDIUM_MOMENTUM` without widening the Strategy Matrix promotion registry. Promotion requires natural P4 reviewability, descriptive P4 Acceptance, exact Rise Profile V3 identity and a complete trade plan. Current natural funnel state at implementation is `WAIT_SAMPLE`; zero canonical output is therefore the required fail-closed result. Negative Rise Profile state applies only to the current generation and fresh `signal_id` generations may requalify. Deployment must preserve exact Git/runtime hash parity, a root-owned scheduler receipt, PAPER-only authority and the LIVE hard block. See `SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1.md`.

<!-- SPOT_V4_WAVE1_UPSTREAM_WAIT_TAXONOMY_V1_20260914 -->
## Wave1 upstream WAIT taxonomy — deployment correction

Runtime verification supersedes the earlier pre-deploy assumption of a root-owned Wave1 scheduler: the active P3→P4 research chain is owned by the `sentinelx` user crontab. P12/FSC V2 therefore follow that owner at +140s/+150s. P12 also preserves upstream `WAIT` before P4 reviewability instead of classifying missing pre-P4 generation/provenance as `REJECT_POLICY`. This does not relax canonical PAPER qualification.


<!-- SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1_20260914 -->
## P4 historical causal replay milestone

Wave1 forward collection remains authoritative, but historical diagnostics now have a causal replay sidecar. The replay must remain outcome-blind during selection and cannot backfill production state. Initial evidence shows the current historical limitation is continuity of exact owner → native signal/provenance artifacts rather than demonstrated P4 over-tightness. Do not relax P4 from the current `STRICT_P4_REVIEWABLE=0` result; improve forward/native evidence continuity and continue measuring the natural cohort.

<!-- SPOT_V4_OWNER_CONTINUITY_V12_20260914 -->
## Owner → native provenance continuity milestone

Wave1 must measure the full causal funnel with durable owner identity. V1.2 removes the accidental dependency on perpetual presence in the transient P2 latest snapshot while preserving activation isolation: only newly stamped registrations may persist. Continue forward evidence collection after deployment and measure owner registrations, current-vs-frozen binding source, native provenance creation, P3 PASS, timing completeness, P4 reviewability and final canonical PAPER qualification. Do not relax P3/P4 from historical sparse evidence.

<!-- SPOT_V4_TP1_ROOM_DECOUPLING_V1_20260915 -->
## Spot V4 TP1 / resistance-room decoupling V1 — 2026-09-15

Corrected BS semantics: the hard 4% requirement is **TP1 distance from entry**, not minimum distance to nearest resistance. Finite resistance room is now observational context; only `INSIDE_ACTIVE_RESISTANCE` remains the S/R room hard block. TP1 >=4%, RR, risk cap, structural invalidation and anti-chase remain enforced. Exact historical replay with pinned freezer/planner dependencies: QTUM/C98/CELR become signal-time geometry/planner complete with TP1 >=4%; ZIL remains geometry-blocked inside active resistance. Planner Evidence Refresh V1.2 propagates that geometry blocker fail-closed and exact-joins P4 by detection/signal/provenance/cutoff while preserving baseline plans. No BE or Binance order change; LIVE remains hard-blocked. See `docs/SPOT_V4_TP1_ROOM_DECOUPLING_V1.md`.

## Crypto-only universe gate V2

SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V2_TELEGRAM supersedes the V1
end-to-end closure.

Requirements:
- 75 exact Binance bStocks excluded.
- PAXG and XAUT excluded.
- High-mover observations filtered.
- MTF tracker intake filtered before Telegram routing.
- No suffix-B heuristic.
- No Strategy Matrix, entry timing, exit policy, BE or LIVE mutation.

Verified evidence:
FRESH_DISCOVERY_RUNS=3
FRESH_DISCOVERY_EXCLUDED_FILE_HITS=0
TELEGRAM_SENDS_AFTER_CUT=22
TELEGRAM_EXCLUDED_LEAKS_AFTER_CUT=0

<!-- SPOT_V4_REARM_POLICY_PARITY_V1_20260916 -->
## 2026-09-16 — Rearm / Requalification Policy Parity V1

Status: source candidate validated; runtime deployment remains controlled.

- Remove stale finite-distance admission vetoes from fresh-generation Rearm and MTF requalification.
- Preserve `INSIDE_ACTIVE_RESISTANCE` as the room hard block.
- Preserve immutable prior generations and require new generation identity + newer causal evidence.
- Preserve structural TP1 2R construction and all support/risk/stop/SMC/freshness/anti-chase/CVD gates.
- Preserve canonical READY and BE/live-order authority boundaries.
- Regression evidence: 24/24 focused pytest and 51/51 broader related pytest.
- Deployment must use exact Git/runtime parity and produce post-deploy documentation/receipt before this item is considered runtime-complete.

## Fresh Generation Clearance Observer V1 — 2026-09-16

Status: source candidate pending controlled deployment.

- Track only causal `INSIDE_ACTIVE_RESISTANCE` blockers from Planner Causal Geometry Audit V1.
- Require natural fresh generation newer than the blocker; old blocked generation remains immutable.
- Verify exact frozen-zone break and retest/hold using closed candles and existing S/R buffer settings.
- Do not use outcome/MFE/MAE/TP settlement for selection.
- Require deployment `forward_not_before` watermark; pre-cutover SYN/ARM/DELL/CRDO are reference-only.
- Preserve P4/P12/P13, canonical READY, PAPER execution and BE/live-order authority.

## Crypto-only universe gate V3 — READY Telegram

V3 closes the independent Multi-Strategy `SIAP ENTRY` route that V2 did not cover. Acceptance requires exact bStocks/PAXG/XAUT rejection before signal creation plus a final Telegram transport firewall. Post-patch evidence must show zero new excluded Multi-Strategy signals and zero excluded READY deliveries. No suffix-B heuristic and no Strategy Matrix, entry timing, exit policy, BE, or LIVE-order mutation are allowed.
