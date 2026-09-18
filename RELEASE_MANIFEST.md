## 2026-09-18 — Research manifest: P2.2 Forward Cohort Preregistration V1

```text
STATUS                         = PREREGISTERED_WAIT_HORIZON
WINDOW_START                   = 2026-09-18T00:00:00Z
WINDOW_END                     = 2026-09-19T00:00:00Z
EVALUATION_NOT_BEFORE          = 2026-09-20T00:00:00Z
METADATA_ROWS_AT_PREREG        = 15
OUTCOME_FIELDS_READ            = NO
PROFILE                        = CONFIRMED_HL_BOS_CONTINUATION
PROFILE_SPECIFIC_BLOCKER       = POST_PUMP_RETRACE
PREVIOUS_INDEPENDENT_ROUTED    = 3
MIN_CUMULATIVE_ROUTED          = 5
MIN_ADDITIONAL_ROUTED          = 2
NEW_SHADOW_SERVICE             = NO
RUNTIME_MUTATION               = NO
P3_IMPLEMENTATION_ALLOWED      = NO
```

## 2026-09-18 — Research manifest: Replay Integrity Hardening V1

```text
AUTHORITY                    = RESEARCH_ONLY
CLOSED_CANDLE_GUARD          = YES
COMPLETE_HORIZON_REQUIRED    = YES
REQUEST_END_IS_CLOSURE_AUTH  = NO
P0_V2_HISTORICAL_SMOKE       = 102/102_PASS
CANDIDATE_V4_PLANNER_CHANGE  = NO
RUNTIME_SOURCE_MUTATION      = NO
P2_STATUS                    = HOLD_SAMPLE
P3_IMPLEMENTATION_ALLOWED    = NO
```

No service restart or runtime deploy is required.

## 2026-09-18 — Research manifest: P2 Independent Historical Holdout V1

```text
MODEL                       = SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2
AUTHORITY                   = RESEARCH_ONLY
PROFILE                     = CONFIRMED_HL_BOS_CONTINUATION
PROFILE_SPECIFIC_BLOCKER    = POST_PUMP_RETRACE
HOLDOUT_ROWS                = 39
HOLDOUT_STOP_FIRST          = 26
HOLDOUT_TP1_FIRST           = 13
PROFILE_ROUTED              = 3
PROFILE_SUCCESSOR_TP1       = 3/3
POSITIVE_CONTROL_RETENTION  = 2/2
MINIMUM_ROUTED_SAMPLE       = 5
P2_HOLDOUT_STATUS           = HOLD_SAMPLE
P3_IMPLEMENTATION_ALLOWED   = NO
PRODUCTION_PROMOTION        = NO
```

Generator recovery plan-selection parity is 99/99 against the 99-row Candidate
V4 development artifact. No active runtime owner changes.

## 2026-09-18 — Research manifest: P2 Profile Characterization V2

```text
MODEL                       = SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2
AUTHORITY                   = RESEARCH_ONLY
PROFILE                     = CONFIRMED_HL_BOS_CONTINUATION
PROFILE_SPECIFIC_BLOCKER    = POST_PUMP_RETRACE
CURRENT_CONTRACT_ROWS       = 7
ROUTED                      = 6
SUCCESSOR_TP1               = 6/6
POSITIVE_CONTROL_RETENTION  = 2/2
ENTRY_DEFECT_REPAIR         = 4/4
P2_RESEARCH_CANDIDATE       = YES
P3_IMPLEMENTATION_ALLOWED   = NO
PRODUCTION_PROMOTION        = NO
```

No active runtime owner changes in this research release.

## 2026-09-18 — Research manifest: Point-in-Time Profile Characterization V1

```text
MODEL               = SPOT_V4_POINT_IN_TIME_PROFILE_CHARACTERIZATION_V1
AUTHORITY           = RESEARCH_ONLY
P3_CANDIDATE_COUNT  = 0
P3_IMPLEMENTATION   = HOLD
PRODUCTION_PROMOTION= NO
```

## 2026-09-18 — Research manifest: Failure Decomposition + Profile Discovery V1

```text
MODEL                  = SPOT_V4_FAILURE_DECOMPOSITION_PROFILE_DISCOVERY_V1
AUTHORITY              = RESEARCH_ONLY
CURRENT_CONTRACT_ROWS  = 78
GOOD                   = 20
ENTRY_GEOMETRY_DEFECT  = 11
ALT_PROFILE            = 12
PROFILE_BLOCKER        = 0
UNRESOLVED             = 35
PRODUCTION_PROMOTION   = NO
NEXT_PLAN              = P2_POINT_IN_TIME_PROFILE_CHARACTERIZATION
```

No active runtime owner changes in this research release.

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

# RELEASE MANIFEST — SPOT V4 RC1 Current Operational State

## Crypto-Only Universe Gate V4 / Research Continuity

**Status: CLOSED / DEPLOYED / VERIFIED — DEFENSE IN DEPTH / NO TRADING-AUTHORITY CHANGE**

```text
Spot ingress exact asset gate
  -> Strategy Matrix
  -> Native Owner registration/continuity exact asset gate
  -> active Native Signal Union exact asset gate
  -> P3 independent route firewall
  -> P4 research
  -> Fresh Generation Clearance exact asset gate
```

The canonical exact bStocks catalog is current through Binance's 2026-09-16 `GPROB`/`RDDTB` Spot additions (77 assets). Persisted excluded artifacts remain immutable audit history but are no longer eligible active inputs. Candidate read-only probe: 6 excluded frozen owner registrations, 26 excluded persisted signal files, and only `SYNUSDT` remains crypto-native from the prior four causal-resistance blocker rows. Deployment completed with exact merged-main/runtime parity and autonomous verification. Canonical closeout receipt is documented in `docs/SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V4_RESEARCH_CONTINUITY.md`; LIVE remains hard-blocked and BE authority is unchanged.


## Current baseline before V5 deployment

| Domain | Current state |
|---|---|
| Strategy version | `4.0.0-rc1-paper` |
| Active runtime | `/home/coin_screener_v4_0_0_rc1_1` |
| Strategy cohort cutover | `2026-08-13T08:08:14Z` |
| Execution mode | Paper only |
| Live order access | Hard-blocked |
| Discovery owner | V4 |
| WATCH / ARMED owner | V4 |
| Canonical paper READY owner | V4 |
| Settlement owner | V4 paper ledger |
| Telegram owner | V4 presentation adapter |
| Base Telegram presentation | `HM_TELEGRAM_INDONESIAN_SIMPLE_V4` |
| Strict firewall | `HM_TELEGRAM_STRICT_SIMPLE_V5_R1` |

Canonical safety remains:

```text
PAPER_TRADING=true
LIVE_TRADING=false
BLOCK_LIVE_ORDER=true
SPOT_V4_PAPER_OWNER=true
```

## P4 Funnel Observability + Acceptance V1

**Status: RESEARCH SOURCE + LIVE READ-ONLY PROBE PASS / NO READY AUTHORITY**

```text
SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1
  P2 route
    -> P2 promotable / blocked
    -> P3 PASS / blocked
    -> P4 eligible
    -> P4 intake accepted
    -> P4 reviewable

SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1
  -> WAIT_SAMPLE | REVIEW | PROMOTION_CANDIDATE | INTEGRITY_FAIL
```

The observer reads only existing P3/P4 artifacts and writes its own evidence. It does not change P2 arbitration, P3 provenance, P4 eligibility, Entry Timing, Entry Planner, canonical READY, Telegram, paper execution, or Live.

The descriptive readiness floor is `10 reviewable routes + 5 unique symbols + 10 complete timing pairs`. It is not a production-performance threshold. Without a separate explicit versioned promotion policy with `approved=true`, the maximum state after that floor is `REVIEW`. `automatic_promotion=false` is invariant.

Initial read-only runtime evidence on 11 September 2026:

```text
FUNNEL_INTEGRITY=PASS
P2_ROUTE=2
P2_BLOCKED=2
P3_PASS=0
P4_REVIEWABLE=0
NO_PROMOTION_CANDIDATE_CELL_MATCHED=1
MULTIPLE_PROMOTABLE_STRATEGY_FAMILIES=1
TIMING_PAIR_COMPLETE=3
ACCEPTANCE_STATUS=WAIT_SAMPLE
READY_ALLOWED=false
```

No cohort/watermark reset, backfill, threshold relaxation, or outcome-based route selection is permitted.

## Durable Research Signal Feed V2

**Status: SOURCE + CANARY READY / AUTONOMOUS PUBLISHER REVIEW / NO ORDER AUTHORITY**

```text
P4F frozen
  -> SPOT_V4_RESEARCH_SIGNAL_ADAPTER_V2
  -> BS-owned one-minute publisher
  -> /mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json
  -> BOTTRADE-EXECUTE read-only research intake
```

The producer contract is owned by BOTTRADE-SPOT. BOTTRADE-EXECUTE must not parse P4F internals, execute BS exporter code, or depend on versioned `/home/coin_screener_v*` paths. The forward cutover remains `2026-09-09T05:52:09.803520Z`.

Canary evidence against current durable P4F produced four post-cutover signals (`MINAUSDT`, `PUMPUSDT`, `KMNOUSDT`, `SAHARAUSDT`), excluded 152 historical P4F rows, and rejected zero rows. `SAHARAUSDT` appeared exactly once. All rows remain `RESEARCH`, `SIMULATE`, `execution_effect=NONE`, and `canonical_execution_eligible=false`.

The autonomous publisher is a dedicated network-isolated BS systemd service/timer. Publisher code/config are staged under `/mnt/spot/research/publisher`; only `/mnt/spot/research/contracts` is writable to the service. Failure is data-plane fail-closed and does not mutate strategy, READY, Telegram, Binance order, Live, or Futures behavior.

Consumer access is deliberately narrower than ordinary directory read access: the `bottrade-execute` service user receives only a POSIX ACL traverse grant (`--x`) on `/mnt/spot`, sufficient to reach `/mnt/spot/research/contracts`. `/mnt/spot` stays non-world-readable and BE receives no write authority under the producer tree. The publisher deploy harness persists this ACL and records it in deployment evidence.

Future incompatible changes require a new major contract and staged dual-publish migration before BE switches. In-place incompatible mutation of V2 is forbidden.

## Strategy Matrix Promotion Registry + Arbitrator V1

**Status: DEPLOYED RESEARCH OBSERVER / NO CANONICAL READY AUTHORITY**

The Strategy Matrix partial-promotion program has completed P1/P2 as a research-only layer:

```text
P1 Promotion Registry       = PASS
P2 Strategy Arbitrator      = PASS
P2.1 Git ↔ runtime parity   = PASS
P2.2 autonomous observer    = PASS
P2.3 deployment receipt     = PASS
P2.4 PR / merge main        = PASS
```

Reviewed promotion-candidate cells are `FAST_MOMENTUM`, `MEDIUM_MOMENTUM`, `MEDIUM_TREND_FOLLOWING`, and `SWING_MOMENTUM`. This status means downstream shadow-review eligibility only. It does not grant READY ownership.

The arbitrator is outcome-blind and fails closed on unknown cells, conflicting strategy families, or the same strategy family appearing in multiple lanes. The natural `TFUELUSDT` acceptance case matched `FAST_MOMENTUM + MEDIUM_MOMENTUM` and produced `LANE_CONFLICT_SHADOW` with no primary owner.

Controlled deployment provenance:

```text
DEPLOY_SOURCE_HEAD=131967c709657a41097445066b6ca40f6ebb45f9
OBSERVER_GIT_BLOB=3c6dfd48bd572dabdd86680ef481b2ce0a685bc8
RUNTIME_SHA256=f89f361f6617e96ada90d2b410b3554c4e0e5882247aac8686ca96b7eefac5f0
GIT_RUNTIME_BLOB_PARITY=PASS
AUTONOMOUS_CADENCE=5_MINUTES_WITH_FLOCK
EXECUTION_EFFECT=NONE
READY_ALLOWED=false
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## P3 causal provenance + P4 shadow intake

**Status: P3 ACCEPTED / P4 DEPLOYED FAIL-CLOSED INTAKE + SWING ADAPTER / WAIT NATURAL REVIEWABLE / NO CANONICAL READY AUTHORITY**

P3 Natural Forward Acceptance passed on the natural `RPLUSDT` schema-1.1 sample and was recorded on current `main` through PR #23. The accepted evidence is native forward provenance, outcome-blind and non-reconstructed.

P4 already owns independent Entry Planner and Entry Timing shadow engines. `SPOT_V4_P3_P4_SHADOW_INTAKE_V1` is therefore a thin gate only:

```text
P3 PROVENANCE_GATE_PASS_SHADOW
        ↓ exact detection_id + primary_cell
existing Entry Planner shadow
        ↓
FAST/MEDIUM → existing Entry Timing paired shadow
SWING       → SPOT_V4_SWING_TIMING_ADAPTER_V1
        ↓
P4_SHADOW_INTAKE_REVIEWABLE | bounded WAIT state
```

FAST/MEDIUM keep `15M structure owner + 5M execution refinement + 1H context non-blocking` and exact `signal_id + provenance_sha256` parity.

`SPOT_V4_SWING_TIMING_ADAPTER_V1` is a separate research-only path. Runtime audit found point-in-time 1H/4H context but no native 1H/4H CHoCH/BOS event channels, so V1 does not invent HTF structure. It requires causal 1H/4H context already frozen upstream, native closed 15M CHoCH→BOS, and a native 5M/15M trigger at or after the 15M BOS. It remains outcome-blind, performs no market fetch, and cannot bypass the existing Entry Planner evidence gate.

Current deployed SWING/P4 evidence:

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

P4 shadow review does not bypass P5 Rise Profile, P6 Final Qualification, P7 Profile-Specific Exit, P8 Paired PROD Shadow, or the explicit P9 cutover gate. Natural P4 reviewable evidence remains required before P5 can advance.

## Presentation successor — V5

**Status: REVIEWED SOURCE / DEPLOY ONLY AFTER TEST + DOC GATES PASS**

```text
PRESENTATION_VERSION   = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT  = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION      = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL        = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
RUNTIME_PATCH          = SPOT_V4_RC1_TELEGRAM_MONITORING_CONTEXT_V5
```

V5 changes `🚀 PEMANTAUAN AWAL` presentation only. It adds:

- immutable detection price and detection timestamp;
- latest observed price and observation timestamp;
- move since detection checkpoint;
- opportunity age;
- presentation lifecycle (`STRUCTURE_FORMING` / `ENTRY_WINDOW_FORMING`);
- optional lane / strategy / profile when causally present;
- optional CHoCH/BOS/trigger provenance when causally present;
- explicit `Struktur causal: BELUM TERSEDIA` when provenance is absent;
- compact human-readable waiting reason;
- explicit `Pemantauan, bukan signal entry` warning.

`🔥 SIAP ENTRY` remains inherited from the existing canonical READY formatter. V5 does not change entry geometry, invalidation, targets, risk, R:R, trigger ownership or PAPER semantics.

Safety declaration:

```text
DOC_IMPACT             = MATERIAL
STRATEGY_CHANGE        = NO
READY_POLICY_CHANGE    = NO
COHORT_RESET           = NO
RISK_CHANGE            = NO
ROOM_CHANGE             = NO
SMC_CHANGE              = NO
ANTI_CHASE_CHANGE       = NO
PAPER_SETTLEMENT_CHANGE= NO
LIVE_ORDER_CHANGE      = NO
```

## Telegram route contract

Routes remain:

```text
V4 WATCH / ARMED -> HM_EARLY_WATCH  -> 🚀 PEMANTAUAN AWAL
V4 READY         -> HM_SMC_CONFIRMED -> 🔥 SIAP ENTRY
SYSTEM           -> SYSTEM           -> ⚙️ SISTEM
```

Delivery remains one editable canonical message per coin/topic/episode with deduplication, debounce and delivery history. Telegram delivery timestamps remain delivery metadata and must not replace market detection timestamps.

## V5 deployment provenance — fill from exact activation evidence

The deploy process must populate the following in the deployment receipt and post-deploy audit:

```text
DEPLOY_SHA=<exact reviewed branch/main SHA>
DEPLOYED_AT=<UTC timestamp>
ACTIVE_RUNTIME=/home/coin_screener_v4_0_0_rc1_1
RUNTIME_HASH_PARITY=PASS
TARGETED_TESTS=PASS
DOCUMENTATION_SYNC=PASS
TELEGRAM_PRESENTATION_V5=PASS
STRATEGY_CHANGE=NO
COHORT_RESET=NO
LIVE_ORDER_CHANGE=NO
```

The strategy cohort clock remains `2026-08-13T08:08:14Z` after a presentation-only V5 deployment.

## Active PAPER strategy

`4.0.0-rc1-paper` remains the active Spot PAPER strategy. The V5 presentation successor does not alter:

- V4 discovery;
- bounded admission;
- generation-scoped blocker ownership;
- fresh-generation rearm;
- continuation acceptance;
- minimum room;
- structural invalidation/risk;
- SMC/CVD/freshness;
- anti-chase;
- canonical READY;
- paper settlement/outcome;
- live-order safety.

## Current research state

The following remain research/hold and are not promoted by V5:

```text
RC1_ENTRY_TIMING_FORENSIC                   = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1                    = HOLD
RC2_MULTI_GENERATION_REPLAY_V2              = HOLD
GENERATION_ANCHORED_INVALIDATION_R1         = HOLD
FULL_PLAN_RECOMPUTE_R2                      = HOLD
READY_DIRECTION_QUALITY_V1                  = HOLD
EXECUTION_FAILURE_TAXONOMY_V1               = HOLD
FAIR_ADMISSION_SCHEDULER_SHADOW_V1          = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_FORENSIC_V3            = ACTIVE SHADOW / RESEARCH
STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1     = DEPLOYED RESEARCH OBSERVER / NO READY AUTHORITY
P3_CAUSAL_PROVENANCE_GATE                   = PASS / NATURAL FORWARD ACCEPTED
P4_P3_P4_SHADOW_INTAKE_V1                   = DEPLOYED / SHADOW ONLY / WAIT NATURAL SAMPLE
P4_SWING_TIMING_ADAPTER_V1                  = DEPLOYED / SHADOW ONLY / WAIT NATURAL SAMPLE
P4_FUNNEL_OBSERVABILITY_V1                  = SOURCE / READ-ONLY RESEARCH
P4_ACCEPTANCE_EVALUATOR_V1                  = SOURCE / WAIT_SAMPLE / NO AUTO PROMOTION
DYNAMIC_HL_ACCEPTANCE_ACTIVE_POLICY         = HOLD / NOT PROMOTED
FINAL_TRIGGER_THRESHOLD_CHANGE              = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                        = BLOCKED
```

V5 presentation must not be interpreted as promotion of any of those research policies.

## Evaluation / live promotion

Live execution remains blocked. Existing evaluation goals remain evidence gates, not guarantees:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

## Runtime / storage

```text
/home/coin_screener_v4_0_0_rc1_1   active frozen V4 runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 rollback history
/home/coin_screener_v3_3_35_package historical evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext                       staging/replay/tmp
/mnt/spot/backup                    retained rollback/config/audit evidence
/mnt/spot/research/publisher        persistent publisher code/config
/mnt/spot/research/contracts        persistent producer-owned research contract path
```

A Git commit does not mutate the frozen runtime. Activation requires exact-SHA deployment and runtime hash verification.

## Documentation ownership

Current source-of-truth documents:

- `README.md`
- `CHANGELOG.md`
- `RELEASE_MANIFEST.md`
- `docs/ARCHITECTURE.md`
- `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`
- `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`
- `docs/SPOT_V4_RESEARCH_SIGNAL_FEED_V2.md`
- `docs/SPOT_V4_P3_P4_SHADOW_INTAKE_V1.md`
- `docs/SPOT_V4_SWING_TIMING_ADAPTER_V1.md`
- `docs/SPOT_V4_P4_OBSERVABILITY_ACCEPTANCE_V1.md`
- `docs/DOCUMENTATION_SYNC_POLICY.md`

No production deployment is complete until code, tests, documentation, exact SHA and deployment evidence agree.

## Spot V4 Signal Planes V1

The Signal Planes V1 source contract remains additive. Research V2 remains simulation-only; canonical READY compatibility remains unchanged; Demo/Testnet/Live execution permission stays downstream in Bottrade-execute; Live remains hard-blocked.

## Stable Research Settlement Feed V1

**Status: SOURCE / REVIEW / NO EXECUTION AUTHORITY**

`SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1` is the producer-owned post-entry companion to pre-entry Research Feed V2. It publishes atomically at `/mnt/spot/research/contracts/spot_v4_research_settlement_feed_v1.json` and is generated only from BS-owned frozen + settlement artifacts. Only finalized/scored/resolved post-cutover outcomes are published.

The contract preserves `source_signal_id`, `generation_id`, source snapshot identity and symbol/time parity; source fingerprint mismatch fails closed. The V2 pre-entry feed remains immutable with respect to outcome publication. `EXECUTION_EFFECT=NONE`, `CANONICAL_EXECUTION_ELIGIBLE=false`, `LIVE_ORDER_CHANGE=NO`, and `FUTURES_CHANGE=NO`.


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


### SPOT_V4_FINAL_SIGNAL_TELEGRAM_DRYRUN_V1\n\nResearch-only source components:  and . Deployment is permitted only from exact merged-main bytes with hash parity and receipt. Canonical READY and actual Telegram delivery remain unchanged.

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

## P2/P3 repair candidate — 2026-09-12

```text
COMPONENT=P2_P3_NATIVE_PROVENANCE_REPAIR
SOURCE_STATUS=DEPLOYED_RESEARCH_SHADOW
ARBITRATOR=SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2
ARBITRATOR_SCHEMA=2.0.0
PROMOTION_REGISTRY_MUTATION=NO
OWNER_POLICY=STATIC_OUTCOME_BLIND_COMPATIBLE_OVERLAP_ONLY
PROVENANCE=SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1
PROVENANCE_MODE=FORWARD_ONLY_AFTER_ACTIVATION_WATERMARK
P3_EXTERNAL_MODEL=SPOT_V4_CAUSAL_PROVENANCE_GATE_V1
P3_COMPAT_RUNNER=V1.1
HISTORICAL_BACKFILL=NO
READY_AUTHORITY=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
REGRESSION_POLICY=ZERO_NOVEL_FAILURES_VS_NORMALIZED_CURRENT_MAIN
RUNTIME_DEPLOYMENT=PASS_CONTROLLED_DEPLOY
```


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


## 2026-09-13 — Post-Terminal Incremental Owner MTF Bridge V1

```text
STATUS                = HOLD / NOT PROMOTED
BASE_SHA              = f3ba5a8456bb
ACTIVE_RUNTIME        = /home/coin_screener_v4_0_0_rc1_1
ACTIVE_OWNER_MODE     = FULL_SELECTED_UNIVERSE
CHANGE_DOMAIN         = PAPER OWNER / GENERATION REARM PARITY
DIRECT_MTF_TO_READY   = NO
GLOBAL_ROOM_CHANGE    = NO
LIVE_ORDER_CHANGE     = NO
```

The source repair makes the active incremental PAPER owner consume the same bounded MTF ENTRY_CANDIDATE trigger/target-aware geometry requalification already used by the legacy rearm owner before `SPOT_V4_GENERATION_REARM_V2`. Deployment has not yet been promoted; the frozen runtime remains unchanged until exact-SHA deployment and receipt verification.
## 2026-09-14 — Macro Scalp Qualification + Invalidation V2

Status: `HOLD / NOT PROMOTED`. `MACRO_SCALP_V1` candidate policy is repaired so CURRENT_PRICE READY requires causal 15m setup CHoCH→BOS, mature support, and risk measured against the setup BOS thesis anchor rather than a tighter micro execution stop. CTSI and LSK are frozen regression fixtures. Existing 2% Macro Scalp risk cap, dynamic room model, Continuation V4 behavior and live-order block remain unchanged. Targeted tests: 28/28 PASS; broader related regression: 77/77 PASS. See `docs/SPOT_V4_MACRO_SCALP_QUALIFICATION_INVALIDATION_V2.md`.\n\n<!-- SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1_20260914 -->
## 2026-09-14 — Wave1 Canonical Qualification V1

```text
SCOPE                    = FAST_MOMENTUM + MEDIUM_MOMENTUM
P12                       = SPOT_V4_FINAL_QUALIFICATION_V1
P13                       = SPOT_V4_FINAL_SIGNAL_CONTRACT_V2
ENTRY_TIMING              = 15M_PRIMARY / 5M_REFINEMENT / 1H_CONTEXT
RISE_PROFILE_JOIN         = EXACT_DETECTION_ID
GENERATION_SOFT_BLOCK     = CURRENT_GENERATION_ONLY
FRESH_REQUALIFICATION     = ALLOWED
P4_ACCEPTANCE_REQUIRED    = YES
SELECTION_USES_OUTCOME    = NO
PAPER_ONLY                = YES
LIVE_EXECUTION            = HARD_BLOCKED
BE_AUTHORITY_CHANGE       = NO
BINANCE_ORDER_CHANGE      = NO
MACRO_SCALP_V2_CHANGE     = NO
```

Exact merged-SHA deployment and receipt evidence are required before operational completion. See `docs/SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1.md`.

<!-- SPOT_V4_WAVE1_UPSTREAM_WAIT_TAXONOMY_V1_20260914 -->
## 2026-09-14 — Wave1 upstream WAIT taxonomy hotfix

```text
UPSTREAM_NON_REVIEWABLE_STATE = WAIT
FULL_IDENTITY_GATE = P4_REVIEWABLE_AND_LATER
READY_RELAXATION = NO
SCHEDULER_OWNER = sentinelx
P12_OFFSET_SECONDS = 140
FSC_V2_OFFSET_SECONDS = 150
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY_CHANGE = NO
```


<!-- SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1_20260914 -->
## 2026-09-14 — P4 Historical Causal Replay V1

```text
MODEL = SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1
AUTHORITY = DIAGNOSTIC_REPLAY_ONLY
RESEARCH_ONLY = YES
SELECTION_USES_OUTCOME = NO
HISTORICAL_BACKFILL = NO
HISTORICAL_STRUCTURE_RECONSTRUCTION = NO
EXISTING_P3_P4_COHORT_MUTATION = NO
CANONICAL_READY_ELIGIBLE = NO
READY_MUTATION = NO
LIVE_EXECUTION = HARD_BLOCKED
P4_RELAXATION = NO
```

Initial audit: `ARBITRATOR_ROUTES=12`, `WAVE1_ROUTES=10`, `PLANNER_COVERAGE=11/12`, `EXACT_PROVENANCE_COVERAGE=1/12`, `STRICT_P4_REVIEWABLE=0`, `STRUCTURAL_P3_PASS=9/47`.

<!-- SPOT_V4_OWNER_CONTINUITY_V12_20260914 -->
## 2026-09-14 — Strategy Owner Continuity V1.2

```text
MODEL = SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_CONTINUITY_V1_2
POLICY = FROZEN_REGISTRATION_POST_ACTIVATION_V1
BASE_NATIVE_PROVENANCE_V1_CHANGE = NO
CURRENT_P2_PRECEDENCE = YES
PRE_POLICY_REGISTRATION_REVIVAL = NO
15M_PRIMARY = YES
5M_REFINEMENT = YES
1H_CONTEXT = UNCHANGED
SELECTION_USES_OUTCOME = NO
HISTORICAL_BACKFILL = NO
HISTORICAL_STRUCTURE_RECONSTRUCTION = NO
P3_RELAXATION = NO
P4_RELAXATION = NO
READY_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```

<!-- SPOT_V4_TP1_ROOM_DECOUPLING_V1_20260915 -->
## Spot V4 TP1 / resistance-room decoupling V1 — 2026-09-15

Corrected BS semantics: the hard 4% requirement is **TP1 distance from entry**, not minimum distance to nearest resistance. Finite resistance room is now observational context; only `INSIDE_ACTIVE_RESISTANCE` remains the S/R room hard block. TP1 >=4%, RR, risk cap, structural invalidation and anti-chase remain enforced. Exact historical replay with pinned freezer/planner dependencies: QTUM/C98/CELR become signal-time geometry/planner complete with TP1 >=4%; ZIL remains geometry-blocked inside active resistance. Planner Evidence Refresh V1.2 propagates that geometry blocker fail-closed and exact-joins P4 by detection/signal/provenance/cutoff while preserving baseline plans. No BE or Binance order change; LIVE remains hard-blocked. See `docs/SPOT_V4_TP1_ROOM_DECOUPLING_V1.md`.

## Crypto-only universe gate V2

SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V2_TELEGRAM

BSTOCK_EXACT_CATALOG=75
PAXG_BLOCKED=YES
XAUT_BLOCKED=YES
SUFFIX_B_HEURISTIC=NO
BS_INGRESS_GUARD=ENABLED
HIGH_MOVER_OBSERVATION_GUARD=ENABLED
MTF_TELEGRAM_TRACKER_GUARD=ENABLED
FRESH_DISCOVERY_EXCLUDED_HITS=0
POSTCUTOVER_TELEGRAM_EXCLUDED_LEAKS=0
STRATEGY_MUTATION=NO
ENTRY_EXIT_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_MUTATION=NO

<!-- SPOT_V4_REARM_POLICY_PARITY_V1_20260916 -->
## Rearm / Requalification Policy Parity V1 — source candidate

```text
DATE=2026-09-16
SOURCE_BRANCH=fix/rearm-policy-parity-v1
EXECUTION_EFFECT=NONE
ROOM_GATE_POLICY=INSIDE_ACTIVE_RESISTANCE_ONLY
ROOM_DISTANCE_HARD_GATE=FALSE
CANONICAL_READY_AUTHORITY_CHANGE=NO
BE_AUTHORITY_CHANGE=NO
SERVICE_RESTART=NO
```

Source blobs and regression evidence are recorded in `docs/SPOT_V4_REARM_POLICY_PARITY_V1.md`. Runtime promotion requires controlled deployment, exact hash parity, post-cutover probes and a deployment receipt.

## SPOT_V4_FRESH_GENERATION_CLEARANCE_OBSERVER_V1

Status: source candidate / forward observer; no execution authority.

```text
MODEL=SPOT_V4_FRESH_GENERATION_CLEARANCE_OBSERVER_V1
INPUT_BLOCKER=SPOT_V4_PLANNER_CAUSAL_GEOMETRY_AUDIT_V1
INPUT_GENERATION=SPOT_V4_INCREMENTAL_GENERATION_STATE_V1
FORWARD_WATERMARK_REQUIRED=YES
SELECTION_USES_OUTCOME=NO
HISTORICAL_STRUCTURE_RECONSTRUCTION=NO
READY_ALLOWED=false
LIVE_ORDER_CHANGE=false
BE_AUTHORITY=NO_CHANGE
```

Scheduler candidate: `spot_v4_p3_p4_shadow_intake_run_v1_5.sh`, appending observation after Planner Causal Geometry Audit V1.

## Crypto-only universe gate V3 — READY Telegram

SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V3_READY_TELEGRAM

BSTOCK_EXACT_CATALOG=75
READY_PRODUCER_EXCLUSION=ENABLED
READY_LIFECYCLE_SETTLEMENT_EXCLUSION=ENABLED
READY_TELEGRAM_WRAPPER_FIREWALL=ENABLED
READY_TELEGRAM_DISPATCH_FIREWALL=ENABLED
READY_RETRY_EXCLUSION=ENABLED
NEW_EXCLUDED_SIGNALS_AFTER_V3_CUT=0
EXCLUDED_READY_TELEGRAM_DELIVERIES_AFTER_V3_CUT=0
STRATEGY_MUTATION=NO
ENTRY_EXIT_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_MUTATION=NO
