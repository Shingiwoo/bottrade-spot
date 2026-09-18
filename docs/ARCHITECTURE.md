## 2026-09-18 — P2.2 Independent Forward Cohort Preregistration V1

- No untouched pre-2026-09-02 `CONTINUATION_V4` cohort exists in the local research archive.
- Next independent cohort is pre-registered for 2026-09-18T00:00Z .. 2026-09-19T00:00Z.
- At preregistration time, 15 matching metadata rows existed and no outcome fields were read.
- Earliest legal evaluation is 2026-09-20T00:00Z after the full 24h horizon.
- Frozen profile, blocker, Candidate V4 reproducer, Manifest Runner V2 and closed-candle guard may not change.
- No new shadow/service is created.
- P2 remains `HOLD_SAMPLE` and P3 remains prohibited.
- See `docs/SPOT_V4_P2_FORWARD_COHORT_PREREGISTRATION_V1.md`.

## 2026-09-18 — Replay Integrity Hardening V1

- Historical replay now separates Binance request `endTime` from replay
  `observed_at` and candle `close_time`.
- Outcome scoring fails closed with `OUTCOME_HORIZON_INCOMPLETE` until the
  full configured horizon has elapsed.
- Research kline access is capped to `observed_at` and discards bars with
  `close_time > observed_at`.
- Candidate V4 planner logic is unchanged; Manifest Runner V2 adds only the
  integrity guard.
- Historical fully elapsed smoke: 102/102 integrity PASS.
- P2 remains `HOLD_SAMPLE`; P3 remains prohibited.
- See `docs/SPOT_V4_REPLAY_INTEGRITY_HARDENING_V1.md`.

## 2026-09-18 — P2 Independent Historical Holdout V1

- Exact Candidate V4 generator provenance was recovered from SentinelX audit and verified against historical bytecode; development plan-selection parity is 99/99.
- Reserved 2026-09-02..06 holdout was opened once with frozen membership: 39 decisive rows (26 STOP_FIRST, 13 TP1_FIRST; 4 canonical exclusions).
- Frozen `CONFIRMED_HL_BOS_CONTINUATION` profile routed 3 rows: AR, NEAR and ZEC; all 3 were TP1_FIRST and both positive controls were retained.
- Pre-registered minimum routed sample is 5, so the result is `HOLD_SAMPLE`, not promotion.
- P3 implementation and production promotion remain prohibited. No strategy/READY/Telegram/paper/live/BE authority mutation.
- See `docs/SPOT_V4_P2_INDEPENDENT_HISTORICAL_HOLDOUT_V1.md`.

## 2026-09-18 — P2 Profile Characterization V2

- First P2 development research candidate is available:
  `CONFIRMED_HL_BOS_CONTINUATION` with profile-specific
  `POST_PUMP_RETRACE` exclusion.
- Development: 6/6 successor TP1, 2/2 positive controls retained, 4/4
  entry-geometry defects repaired.
- `POST_PUMP_RETRACE` is NOT a global blocker.
- 5M/15M 5/5 ZigZag-style structure remains context only; HH/HL engine is not
  replaced.
- P3 canonical/profile entry implementation remains HOLD until exact generator
  provenance is reproducible and independent historical holdout passes.
- See `docs/SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2.md`.

## 2026-09-18 — Point-in-Time Profile Characterization V1

- P2 evaluates P1 hypotheses using causal event sequences and positive-control retention.
- No profile currently qualifies for P3 profile-specific entry implementation.
- P3 remains HOLD; no canonical entry ownership changes.
- See `docs/SPOT_V4_POINT_IN_TIME_PROFILE_CHARACTERIZATION_V1.md`.

## 2026-09-18 — Failure Decomposition + Profile Discovery V1

- P1 implements the cross-sector profile-discovery direction as research-only evidence.
- A historical failure is not converted directly into a blocker. Current research classes are `GOOD`, `ENTRY_GEOMETRY_DEFECT`, `ALT_PROFILE`, `PROFILE_BLOCKER`, and `UNRESOLVED`, with management-profile hypotheses carried separately where appropriate.
- Current-contract result: 78 rows; 20 GOOD, 11 entry-geometry defects, 12 alternate-profile hypotheses, 35 unresolved, and 0 promoted blockers.
- P2 is the next authorized step and must identify profiles using only point-in-time causal features.
- See `docs/SPOT_V4_FAILURE_DECOMPOSITION_PROFILE_DISCOVERY_V1.md`.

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

## Crypto-only boundary across persistence

Asset eligibility is an invariant across both fresh discovery and persisted research state:

```text
Binance Spot exchangeInfo / ticker
        ↓ exact crypto-only membership gate
current Strategy Matrix / P2
        ↓
Owner registration + frozen continuity
        ↓ exact crypto-only membership gate
active native-signal union
        ↓
P3 causal provenance route firewall
        ↓
P4 / causal geometry / fresh-generation observer
        ↓
final qualification / contract
```

The exact bStocks membership catalog is current through the 2026-09-16 `GPROB`/`RDDTB` Binance Spot additions (77 assets). Historical excluded files are retained for provenance, never treated as active continuity. This prevents a pre-gate bStock owner registration from bypassing the current clean scanner after it disappears from current P2. The canonical classifier is exact membership; symbol suffix heuristics are forbidden.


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

The Strategy Matrix promotion work is a separate research decision-intelligence path and is not inserted into canonical READY ownership yet:

```text
V4 discovery / opportunity evidence
        ↓
Strategy Matrix Shadow V1
        ↓
Promotion Registry V1
        ↓
Conservative Strategy Arbitrator V1
        ↓
P3 Causal Provenance Gate
        ↓
P4 P3→P4 Shadow Intake Gate
        ↓
        ├── FAST/MEDIUM → existing Entry Timing Paired Shadow
        └── SWING       → SWING Timing Adapter V1
        ↓
existing Entry Planner shadow
        ↓
P4 Funnel Observability V1       ┐
P4 Acceptance Evaluator V1       ├─ read-only evidence plane
                                 ┘
        ↓ natural evidence only
P5 Rise Profile mapping
        ↓
P6 Final Qualification
        ↓
P7 Profile-Specific Exit
        ↓
P8 Paired PROD Shadow
        ↓
P9 Partial PROD Cutover — only after explicit acceptance
```

P1/P2 are deployed as a research observer only. Four cells are currently marked `PROMOTION_CANDIDATE` for downstream shadow review: `FAST_MOMENTUM`, `MEDIUM_MOMENTUM`, `MEDIUM_TREND_FOLLOWING`, and `SWING_MOMENTUM`.

The arbitrator does not invent lane precedence. A same-family multi-lane match such as `FAST_MOMENTUM + MEDIUM_MOMENTUM` produces `LANE_CONFLICT_SHADOW`; multiple promotable families produce `STRATEGY_CONFLICT_SHADOW`; unknown cells fail closed. Only one unconflicted promotion-candidate cell may be exposed as a reviewable primary owner, and even then `READY_ALLOWED=false` and `EXECUTION_EFFECT=NONE`.

P3 Natural Forward Acceptance is complete. The accepted natural schema-1.1 sample was native forward evidence, outcome-blind, and not historically reconstructed. P3 still grants only `p4_shadow_eligible`; it does not grant READY authority.

`SPOT_V4_P3_P4_SHADOW_INTAKE_V1` is deliberately a thin gate over the existing P4 engines, not a replacement entry engine. It admits only P3 routes with `PROVENANCE_GATE_PASS_SHADOW`, `p4_shadow_eligible=true`, `p2_promotable=true`, `READY_ALLOWED=false`, and `EXECUTION_EFFECT=NONE`.

Exact joins are fail-closed:

```text
Planner: detection_id + primary_cell
FAST/MEDIUM timing: signal_id + detection_id + symbol + lane + provenance_sha256
SWING timing: signal_id + detection_id + symbol + primary_cell + provenance_sha256
```

FAST/MEDIUM timing semantics remain unchanged:

```text
15M structure owner
+ 5M execution refinement
+ 1H context non-blocking
```

SWING has a separate adapter because the current native provenance does not expose 1H/4H CHoCH/BOS channels. `SPOT_V4_SWING_TIMING_ADAPTER_V1` therefore does not infer HTF structure. It consumes point-in-time 1H/4H macro/relative-strength context already frozen upstream, then requires native closed 15M CHoCH→BOS and a native 5M/15M trigger at or after the 15M BOS.

```text
SWING route accepted by P2/P3
        ↓
1H/4H point-in-time context
(no synthetic HTF structure)
        ↓
native 15M CHoCH → BOS
        ↓
native 5M/15M trigger >= 15M BOS
        ↓
SWING_TIMING_ENTRY_WINDOW_OPEN
        ↓
existing Entry Planner evidence gate
        ↓
P4_SHADOW_INTAKE_REVIEWABLE
```

The SWING adapter remains research-only. It performs no market fetch, historical reconstruction or outcome-based selection, and cannot bypass missing invalidation/target evidence in the Entry Planner. P5 Rise Profile remains a separate downstream owner and is not used by the adapter.

P4 intake reads existing planner/timing roots only. It does not reset their cohorts or watermarks, fetch market data, reconstruct missing CHoCH/BOS, create READY, or mutate strategy/Telegram/orders.

### P4 observability and readiness plane

`SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1` is a passive consumer of P3 and P4 observer output. It records stage counts and blocker taxonomy without modifying upstream state:

```text
P2_ROUTE
  ├─ P2_PROMOTABLE
  └─ P2_BLOCKED
        ↓
P3_PASS / P3_BLOCKED
        ↓
P4_ELIGIBLE
        ↓
P4_INTAKE_ACCEPTED
        ↓
P4_REVIEWABLE
```

Each route is deduplicated by a hash derived from `detection_id + signal_id + primary_cell + provenance_sha256`. A time-independent snapshot hash prevents repeated identical scans from inflating the observer history.

`SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1` consumes only the observability evidence plus the existing paired timing outcome summary. Its descriptive readiness floor is:

```text
P4_REVIEWABLE >= 10
UNIQUE_SYMBOLS >= 5
TIMING_PAIR_COMPLETE >= 10
```

These numbers are descriptive minima, not trading-performance thresholds. At the floor, state is only `REVIEW`. `PROMOTION_CANDIDATE` requires a separate explicit approved/versioned policy artifact and still never auto-promotes. `automatic_promotion=false` and `decision_effect=NONE` are hard invariants.

Initial live probe on 11 September 2026 confirms the observer is explaining the funnel rather than changing it: two routes are blocked by P2, zero are currently P4 reviewable, and the evaluator remains `WAIT_SAMPLE`.

Current research-path safety boundary:

```text
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SELECTION_USES_OUTCOME=NO
HISTORICAL_STRUCTURE_RECONSTRUCTION=NO
MARKET_FETCH=NO
COHORT_RESET=NO
WATERMARK_RESET=NO
HISTORICAL_BACKFILL=NO
```

This research path therefore cannot bypass the existing canonical V4 generation/rearm/READY path. P4–P8 evidence gates remain mandatory before P9 can even be considered.

## Telegram presentation plane

The presentation plane is downstream of strategy state and upstream only of Telegram delivery. It is not part of qualification.

```text
V4 WATCH / ARMED event
        ↓
observation snapshot
        ↓
Telegram presentation adapter
        ↓
monitoring context formatter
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

V5 adds observational context to pre-READY messages only:

```text
DETECTION FACTS
  checkpoint_price
  first_discovered_at / checkpoint_at

CURRENT FACTS
  last_price
  last_forward_return_pct
  last_observed_at
  opportunity age

PRESENTATION CONTEXT
  lifecycle
  optional lane / strategy / profile
  optional CHoCH/BOS/trigger provenance
  human-readable wait reason
```

These namespaces must remain distinct from Telegram delivery metadata:

```text
MARKET DETECTION          != TELEGRAM FIRST SEND
CURRENT MARKET OBSERVATION!= TELEGRAM LAST EDIT
```

### No-invention rule

The presentation adapter may render causal structure only when the stage event contains the corresponding fields, either directly or through `structure_provenance`.

Recognized examples:

```text
first_choch_tf / first_choch_at
first_bos_tf   / first_bos_at
entry_trigger_tf / entry_trigger_type / entry_trigger_at
trigger_timeframe / trigger_source / trigger_at
```

If those fields are absent:

```text
Struktur causal: BELUM TERSEDIA
```

A generic structure score must never be converted into a synthetic CHoCH/BOS timestamp.

### Presentation lifecycle mapping

```text
V4_WATCH        -> STRUCTURE_FORMING
V4_ARMED        -> ENTRY_WINDOW_FORMING
V4_SHADOW_READY -> READY
```

This mapping is display-only and cannot promote a state.

## Telegram delivery state

The existing delivery engine remains unchanged in ownership and keeps:

- one editable canonical message per coin/topic/episode;
- `message_id`;
- `first_sent_at`;
- `last_edited_at`;
- material hash/deduplication;
- edit debounce;
- message/delivery history;
- close/archive behavior.

V5 presentation version is included in material identity so an existing eligible monitoring message can refresh once after presentation activation.

## Safety boundary

V5 explicitly preserves:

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

It must not alter:

- discovery admission;
- generation/rearm rules;
- room threshold;
- invalidation/risk;
- reward:risk;
- SMC/CVD/freshness;
- anti-chase;
- READY creation;
- canonical entry/TP/SL geometry;
- paper settlement;
- live-order safety.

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

Telegram must not expose these internal IDs as user market facts.

## Active safety invariants

```text
MIN_ROOM_PCT        = 4.0
MIN_REWARD_RISK     = 2.0
LIVE_TRADING        = false
BLOCK_LIVE_ORDER    = true
```

Current research does not silently promote new thresholds, fast-entry replacements, stop widening, scheduler changes, dynamic-HL policy or live execution.

## Research boundary

The following remain separate from active strategy semantics:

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
STRATEGY_MATRIX_PROMOTION_ARBITRATOR   = DEPLOYED RESEARCH OBSERVER / NO READY AUTHORITY
P3_CAUSAL_PROVENANCE_GATE              = PASS / NATURAL FORWARD ACCEPTED
P4_P3_P4_SHADOW_INTAKE_V1              = DEPLOYED / SHADOW ONLY / WAIT NATURAL SAMPLE
P4_SWING_TIMING_ADAPTER_V1             = DEPLOYED / SHADOW ONLY / WAIT NATURAL SAMPLE
P4_FUNNEL_OBSERVABILITY_V1             = SOURCE / READ-ONLY RESEARCH
P4_ACCEPTANCE_EVALUATOR_V1             = SOURCE / WAIT_SAMPLE / NO AUTO PROMOTION
```

Telegram Monitoring Context V5 is not evidence of promotion for any research policy.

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

V5 is a BOTTRADE-SPOT presentation concern and does not grant downstream execution permission.

### Durable Research Contract V2

The research boundary is producer-owned and decoupled from BS runtime layout:

```text
BOTTRADE-SPOT internal P4F frozen
        ↓
SPOT_V4_RESEARCH_SIGNAL_ADAPTER_V2
        ↓ atomic publish
/mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json
        ↓ read-only contract
BOTTRADE-EXECUTE Research Intake
```

Only BOTTRADE-SPOT may interpret P4F internals. BOTTRADE-EXECUTE must not scan `paper/frozen`, run BS exporter code, or depend on `/home/coin_screener_v*`. The V2 envelope contains causal pre-outcome signal geometry and explicit provenance and forbids outcome/MFE/MAE/future-candle/settlement leakage.

The publisher runtime is autonomous and BS-owned: `spot-v4-research-feed-v2.timer` invokes a network-isolated oneshot service approximately once per minute. Publisher code/config live under `/mnt/spot/research/publisher`; only the contract output lives under `/mnt/spot/research/contracts`. The active P4F source path is producer configuration in `source.env`, so a future BS runtime directory change is repaired entirely on the BS side and does not change the BE contract path.

The cross-service filesystem boundary is intentionally least-privilege. `/mnt/spot` remains private to the producer by default; only the dedicated `bottrade-execute` account receives a POSIX ACL traverse grant (`--x`) on that parent. Readable contract directories/files underneath remain read-only to the consumer, and no BE write permission is introduced. Publisher deployment must reassert this ACL so reboot/redeploy cannot silently break contract reachability.

Publisher failure is isolated from the canonical strategy/READY/Telegram planes. A missing or stale publication is treated downstream as a research data-plane health failure; it cannot create READY, orders, or fills.

The migration cutover remains immutable at `2026-09-09T05:52:09.803520Z`. An incompatible producer change requires dual-publish of the old and new major contract, BE compatibility first, consumer switch second, and retirement of the old contract only after health acceptance.

## Deployment / provenance rule

A presentation deployment requires:

1. reviewed exact Git SHA;
2. targeted presentation regression PASS;
3. documentation sync PASS;
4. runtime file/hash parity PASS;
5. existing READY/safety regressions unchanged;
6. retained deployment receipt;
7. post-deploy Telegram presentation probe PASS.

The same exact-SHA/hash-parity/receipt discipline applies to research observers and contract publishers. Research deployment does not grant production ownership.

The strategy cohort remains unchanged for a presentation-only deployment.

## Documentation ownership

Architecture/presentation changes must synchronize:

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

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).

## Separate pre-entry and post-entry research contracts

The cross-repo research boundary has two deliberately separate planes:

```text
PRE-ENTRY
P4F frozen -> SPOT_V4_RESEARCH_SIGNAL_FEED_V2 -> BE qualification

POST-ENTRY
P4F identity + settlement -> SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1 -> BE settlement/promotion evidence
```

Outcome fields must never be backfilled into Research Feed V2. BS owns the internal join and verifies snapshot/fingerprint parity; BE reads only stable public contracts. Settlement V1 publishes only finalized/scored/resolved evidence and remains research-only (`execution_effect=NONE`, non-canonical). A settlement consumer may append research simulation observations but must not create orders, fills, positions, Live execution, or Futures execution.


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


### SPOT_V4_FINAL_SIGNAL_TELEGRAM_DRYRUN_V1\n\nDownstream research plane:  → research Final Signal Contract → Telegram dry-run renderer. Blocked/non-reviewable P4 routes produce . The contract preserves exact detection/signal/cell/provenance identity and does not synthesize P8 Rise Profile, P12 qualification, SL/TP, or P14 exit policy.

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

## P2/P3 deterministic ownership and native causal provenance — 2026-09-12

The next-generation shadow funnel uses the following fail-closed ownership boundary:

```text
Strategy Matrix Shadow V1
        -> frozen promotion registry
        -> Strategy Arbitrator V2
             compatible promotable overlap -> one deterministic owner
             unknown/incompatible/unranked -> fail closed
        -> activation-watermarked owner registration
        -> native closed 15M CHoCH
        -> native closed 15M BOS after CHoCH
        -> native 5M refinement at/after BOS
        -> immutable research provenance
        -> P3 Causal Provenance Gate V1 contract (V1.1 compatibility)
        -> existing P4 shadow intake / timing / planner
```

Ownership and provenance are research-plane semantics only. The registry is not expanded by this repair, outcome data cannot influence arbitration, pre-registration structure cannot be backfilled, and no stage in this path creates canonical READY or exchange-order permission. Existing P4 acceptance thresholds, watermarks and cohorts remain unchanged.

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


### POST_TERMINAL_INCREMENTAL_OWNER_MTF_BRIDGE_V1 — SOURCE REPAIR

**Status: HOLD / NOT PROMOTED.** Runtime forensics on `LSKUSDT` showed that the active `FULL_SELECTED_UNIVERSE` incremental PAPER owner continued producing fresh generations after a terminal signal but skipped `SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1`, while the legacy rearm owner already applied that bridge before Generation Rearm V2.

The repaired ownership order is:

```text
fresh generation
-> incremental owner evaluation
-> optional active MTF ENTRY_CANDIDATE requalification
-> target-aware MTF entry geometry when eligible
-> SPOT_V4_GENERATION_REARM_V2
-> support / maturity / risk / stop / SMC / freshness / anti-chase / CVD
-> V4_SHADOW_READY when all final gates pass
-> existing PAPER canonical freeze path
```

The bridge remains pre-rearm input only. It does not directly create READY, does not reuse terminal-generation SL/room/signal identity, does not change non-MTF global room policy, and does not enable live orders. See `docs/SPOT_V4_POST_TERMINAL_INCREMENTAL_OWNER_MTF_BRIDGE_V1.md`.
## 2026-09-14 — Macro Scalp Qualification + Invalidation V2

Status: `HOLD / NOT PROMOTED`. `MACRO_SCALP_V1` candidate policy is repaired so CURRENT_PRICE READY requires causal 15m setup CHoCH→BOS, mature support, and risk measured against the setup BOS thesis anchor rather than a tighter micro execution stop. CTSI and LSK are frozen regression fixtures. Existing 2% Macro Scalp risk cap, dynamic room model, Continuation V4 behavior and live-order block remain unchanged. Targeted tests: 28/28 PASS; broader related regression: 77/77 PASS. See `docs/SPOT_V4_MACRO_SCALP_QUALIFICATION_INVALIDATION_V2.md`.\n\n<!-- SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1_20260914 -->
## Wave1 P12/P13 canonical PAPER qualification

The first bounded canonical qualification lane is:

```text
Strategy Matrix / Arbitrator
 -> native owner + P3 causal provenance
 -> P4 planner/timing reviewable
 -> P4 Acceptance
 -> exact detection_id Rise Profile V3
 -> P12 Final Qualification V1
 -> P13 Final Signal Contract V2
 -> CANONICAL READY PAPER
```

Scope is limited to `FAST_MOMENTUM` and `MEDIUM_MOMENTUM`. FAST/MEDIUM retain `15M structure owner -> 5M execution refinement -> 1H context`. `detection_id` remains the opportunity join key while `signal_id` remains generation identity. A no-edge/weak Rise Profile decision is generation-scoped and cannot blacklist the symbol or suppress a later fresh generation. P12 cannot bypass P4 Acceptance or incomplete stop/target/risk evidence. LIVE remains hard-blocked and BE is unchanged. See `SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1.md`.

<!-- SPOT_V4_WAVE1_UPSTREAM_WAIT_TAXONOMY_V1_20260914 -->
## Wave1 upstream WAIT boundary

P12 separates upstream maturation from post-P4 contract validation. A Wave1 route that has not reached `P4_SHADOW_INTAKE_REVIEWABLE` remains `WAIT` and may legitimately lack `signal_id` / provenance. Once P4 declares the route reviewable, complete causal identity, planner evidence, Acceptance and Rise Profile gates are mandatory and fail closed. Runtime scheduling follows the existing `sentinelx` research chain; P12/FSC V2 run at +140s/+150s after the established +90/+100/+110/+120/+130 sequence.


<!-- SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1_20260914 -->
## P4 Historical Causal Replay V1 — diagnostic sidecar

`SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1` is outside the production decision path. It reads historical Arbitrator V2 snapshots plus stored signal/provenance/planner/timing artifacts, freezes the first point-in-time owner per `detection_id`, then delegates validation to the current P3/P4 code. Missing historical evidence remains WAIT; it is never reconstructed. The replay cannot mutate P3/P4 cohorts, canonical READY, PAPER execution, Telegram or LIVE orders. Its purpose is funnel/bottleneck and false-negative forensics before any threshold tuning.

<!-- SPOT_V4_OWNER_CONTINUITY_V12_20260914 -->
## Strategy Owner Continuity V1.2

Owner registration is an immutable opportunity-ownership event, while P2 `latest.json` is a transient current snapshot. For registrations created after the V1.2 activation watermark, loss of the route from a later snapshot no longer acts as an implicit timeout. The frozen registration can remain the owner for native causal structure observation. A currently present P2 route always takes precedence and must match the frozen detection/symbol/cell/lane/strategy and safety contract exactly. Pre-policy registrations remain fail-closed. Downstream P3/P4, planner/timing identity and execution authority are unchanged.

<!-- SPOT_V4_TP1_ROOM_DECOUPLING_V1_20260915 -->
## Spot V4 TP1 / resistance-room decoupling V1 — 2026-09-15

Corrected BS semantics: the hard 4% requirement is **TP1 distance from entry**, not minimum distance to nearest resistance. Finite resistance room is now observational context; only `INSIDE_ACTIVE_RESISTANCE` remains the S/R room hard block. TP1 >=4%, RR, risk cap, structural invalidation and anti-chase remain enforced. Exact historical replay with pinned freezer/planner dependencies: QTUM/C98/CELR become signal-time geometry/planner complete with TP1 >=4%; ZIL remains geometry-blocked inside active resistance. Planner Evidence Refresh V1.2 propagates that geometry blocker fail-closed and exact-joins P4 by detection/signal/provenance/cutoff while preserving baseline plans. No BE or Binance order change; LIVE remains hard-blocked. See `docs/SPOT_V4_TP1_ROOM_DECOUPLING_V1.md`.

## Crypto-only Spot universe boundary V2

SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V2_TELEGRAM adds defense in depth at:

Binance Spot exchangeInfo
-> BS get_all_tickers exact exclusion
-> high-mover canonical observations exact exclusion
-> MTF latest_tracker_rows exact exclusion
-> Telegram lifecycle routing

This boundary performs universe hygiene only. Strategy Matrix, Rise Profile,
entry/exit ownership and BE remain downstream and unchanged.

Exact asset membership is used instead of suffix matching.

<!-- SPOT_V4_REARM_POLICY_PARITY_V1_20260916 -->
## Rearm / Requalification room-policy parity

Fresh-generation requalification is generation-scoped. A blocked generation remains immutable and historical; only a distinct generation with newer causal evidence may be evaluated again. Rearm and MTF entry requalification use the same structural room admission semantics as current Planner/Promotion: finite resistance distance is telemetry, while entry containment inside active resistance is a hard block. Structural TP construction, support maturity, risk/stop safety, SMC direction, freshness, anti-chase, CVD confirmation, canonical READY ownership and BE execution authority remain separate gates.

## Fresh generation after causal resistance block

The post-P4 observability chain may now append `SPOT_V4_FRESH_GENERATION_CLEARANCE_OBSERVER_V1` after Planner Causal Geometry Audit V1. The observer reads natural generation checkpoints and exact blocker-zone provenance; it does not reconstruct strategy structure or create READY. Official evidence is bounded by an immutable deployment watermark.

## Crypto-only boundary V3 — Multi-Strategy READY path

The crypto-only boundary also applies to the independent READY pipeline:

Binance/Early discovery -> Multi-Strategy candidate -> exact excluded-symbol gate -> strategy geometry/SignalStore -> lifecycle gate -> Telegram wrapper gate -> final dispatch gate.

Excluded assets never obtain a new Multi-Strategy paper signal after V3. Historical excluded records remain auditable but are skipped by lifecycle settlement/retry and cannot reach Telegram transport. This is universe hygiene only; Strategy Matrix and BE ownership remain unchanged.


## Cross-sector profile-discovery research direction — 2026-09-18

All future work touching Entry Plan Quality, failure analysis, strategy/profile
discovery, risk/SL, target behavior, Profile-Specific Exit, or the BS→BE plan
contract must read:

`docs/SPOT_V4_PROFILE_DISCOVERY_FAILURE_DECOMPOSITION_DIRECTION_V1.md`

The governing rule is:

```text
BAD CASE != AUTOMATIC BLOCKER

BAD / FAILURE
→ ENTRY_GEOMETRY_DEFECT
→ ALT_PROFILE
→ MANAGEMENT_PROFILE
→ PROFILE_BLOCKER
→ UNRESOLVED
```

Outcome data may be used for historical discovery/mining, but production or
forward-shadow profile identity must use only point-in-time causal evidence.
Blockers discovered for one character profile must not silently become global.
Strategy family remains distinct from character profile, entry archetype, and
exit/management profile. Old terminal generations remain immutable; any
requalification requires a fresh causal generation.

This is a research-governance direction only and does not mutate canonical
READY, paper/live execution, Telegram behavior, or BE authority.
