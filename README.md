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

P2 now has a development-qualified research candidate:
`CONFIRMED_HL_BOS_CONTINUATION` with a profile-specific
`POST_PUMP_RETRACE` blocker. Development is 6/6 successor TP1 with 100%
positive-control retention and 100% repair of the matched P1 entry-geometry
defects. This is research-only; P3 remains HOLD until independent historical
holdout validation. See `docs/SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2.md`.

## 2026-09-18 — Point-in-Time Profile Characterization V1

P2 is complete and HOLDs P3: no causal profile currently meets both successor-performance and positive-control-retention acceptance. See `docs/SPOT_V4_POINT_IN_TIME_PROFILE_CHARACTERIZATION_V1.md`.

## 2026-09-18 — Failure Decomposition + Profile Discovery V1

P1 profile research is now reproducible from the current-contract historical cohort. It classifies failures into entry-geometry, alternate-profile, and unresolved research buckets without promoting any blocker or production rule. Outcome-derived labels remain research-only; P2 must reconstruct any candidate profile from point-in-time causal features before forward use. See `docs/SPOT_V4_FAILURE_DECOMPOSITION_PROFILE_DISCOVERY_V1.md`.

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

# Binance Spot Coin Screener — Current V4 RC1 Paper System

> **Paper research only.** Live Binance orders remain hard-blocked. Software tests and operational PASS results do not prove trading profitability.

## Current operational baseline

```text
ACTIVE_STRATEGY        = 4.0.0-rc1-paper
ACTIVE_RUNTIME         = /home/coin_screener_v4_0_0_rc1_1
STRATEGY_COHORT_CUTOVER= 2026-08-13T08:08:14Z
EXECUTION_MODE         = PAPER_ONLY
LIVE_TRADING           = false
BLOCK_LIVE_ORDER       = true
```

Git is the source of truth; the active runtime is a frozen snapshot. Advancing a Git branch does not mutate the running runtime. Deployment must use an exact reviewed SHA with runtime hash parity and a retained deployment receipt.

## Crypto-only eligibility is end-to-end

BS eligibility is crypto-native only. The canonical exact-membership helper `screener_v33.config.is_excluded_spot_symbol()` applies not only at Binance Spot ingress/Telegram boundaries, but also to persisted research continuity. Frozen owner registrations or historical native signals for bStocks/other excluded asset classes may remain on disk as audit evidence, but they must not re-enter the active native-signal union, P3/P4 route population, Fresh Generation Clearance cohort, canonical READY, or BE execution path.

Crypto-Only V4 specifically closes the Owner Continuity/P3 research gap while preserving V1–V3 ingress and Telegram protections. The exact Binance bStocks deny-set is current through the 2026-09-16 `GPROB`/`RDDTB` Spot additions (77 assets). It introduces no suffix-`B` heuristic and makes no Strategy Matrix, timing, READY, BE, or LIVE-order policy change. See [`docs/SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V4_RESEARCH_CONTINUITY.md`](docs/SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V4_RESEARCH_CONTINUITY.md).

## P4 natural-evidence observability

While natural P4 evidence accumulates, `SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1` and `SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1` provide a read-only research view of the P2 → P3 → P4 funnel. They do not relax P2/P3/P4 eligibility, reset any cohort/watermark, backfill history, create READY, or mutate paper/Telegram/Live behavior.

The readiness evaluator uses `10 P4 reviewable routes + 5 unique symbols + 10 complete timing pairs` only as a descriptive minimum. Reaching that minimum produces `REVIEW`, not automatic promotion. `PROMOTION_CANDIDATE` additionally requires a separate explicit versioned policy with `approved=true`; `automatic_promotion=false` is invariant.

Initial live read-only probe on 11 September 2026 remains `WAIT_SAMPLE`: two current routes are blocked upstream by P2 (`NO_PROMOTION_CANDIDATE_CELL_MATCHED=1`, `MULTIPLE_PROMOTABLE_STRATEGY_FAMILIES=1`), with `P4_REVIEWABLE=0`. Existing paired timing has 3 complete pairs. No threshold is changed to manufacture a sample.

See [`docs/SPOT_V4_P4_OBSERVABILITY_ACCEPTANCE_V1.md`](docs/SPOT_V4_P4_OBSERVABILITY_ACCEPTANCE_V1.md).

## Active PAPER ownership

Current V4 ownership remains:

```text
Binance Spot public data
        ↓
V4 native discovery
        ↓
V4 tracker / admission
        ↓
V4 generation / rearm
        ↓
WATCH / ARMED / BLOCKED
        ↓
canonical V4 PAPER READY
        ├── Telegram presentation
        └── immutable paper freeze
                 ↓
           settlement / cohort evidence
```

The active PAPER strategy preserves generation-scoped blockers, fresh-generation rearm, room/risk/SMC/CVD/freshness/anti-chase validation and canonical READY ownership.

Do not loosen safety gates solely to increase signal count.

## ACTIVE PRESENTATION — Telegram Monitoring Context V5

The approved presentation successor is:

```text
PRESENTATION_VERSION  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION     = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL       = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
```

Canonical topics remain unchanged:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
⚙️ SISTEM
```

### PEMANTAUAN AWAL V5

V5 makes detection timing explicit instead of showing only a price:

```text
🚀 PEMANTAUAN AWAL

$COIN/USDT
Status: 🔵 MENUNGGU TRIGGER
# or: 🟠 MENUNGGU KONFIRMASI

📍 DETEKSI AWAL
Harga : <first/checkpoint price>
Waktu : <first detection time in WIB>

📊 KONDISI SEKARANG
Harga : <latest observed price>
Move  : <move from detection>
Umur  : <opportunity age>
Update: <latest observation time in WIB>

🔎 SETUP
Lifecycle: <presentation lifecycle>
Lane     : <when available>
Strategy : <when available>
Profile  : <when available>

Struktur:
CHoCH / BOS / Trigger + TF + time, only when causally present
# otherwise:
Struktur causal: BELUM TERSEDIA

Signal entry: BELUM
⚠️ Pemantauan, bukan signal entry.
```

The presentation distinguishes immutable market detection facts from mutable current observation facts and from Telegram delivery timestamps.

Causal structure is **never invented**. If CHoCH/BOS/trigger provenance is not present in the stage event, Telegram says it is unavailable instead of synthesizing a structure event from a score.

### SIAP ENTRY remains unchanged

`🔥 SIAP ENTRY` remains canonical READY only and retains the existing execution geometry contract:

```text
Entry
Invalid / SL
TP1..TPn
Risk
R:R TP1
Trigger TF
Trigger
Trigger closed
Status: ✅ READY
Mode: PAPER TRADE
```

V5 does not create READY and does not change strategy/risk/execution semantics.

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

See [`docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## Telegram delivery behavior

Delivery remains one editable canonical message per coin/topic/episode. Material changes edit the same message where Telegram permits it. Existing message ID, first-send/edit timestamps, deduplication, debounce and delivery history stay operational metadata.

V5 presentation version is part of material identity so an already-active eligible monitoring message can be refreshed once after cutover without changing strategy state.

Internal generation IDs, runtime-version diagnostics and raw debug blockers remain outside the user trading topic.

## Active research / not promoted

Current research state remains separate from the V5 presentation change:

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

`SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1` freezes reviewed promotion-candidate metadata and resolves only unambiguous Strategy Matrix ownership for downstream shadow review. Same-family multi-lane and multi-family conflicts fail closed. It is autonomous at five-minute cadence but remains `EXECUTION_EFFECT=NONE` and `READY_ALLOWED=false`.

P3 Natural Forward Acceptance is complete. P4 uses `SPOT_V4_P3_P4_SHADOW_INTAKE_V1` as a thin fail-closed bridge into the existing Entry Planner and timing shadows. It admits only exact P3 PASS routes and joins planner evidence by `detection_id + primary_cell`. Existing P4 cohorts and watermarks remain unchanged.

FAST/MEDIUM retain the existing research contract: `15M structure owner + 5M execution refinement + 1H context non-blocking`, with exact `signal_id + provenance_sha256` parity.

SWING now has a separate adapter, `SPOT_V4_SWING_TIMING_ADAPTER_V1`, instead of inheriting FAST/MEDIUM semantics. Runtime audit found point-in-time 1H/4H macro/relative-strength context but no native 1H/4H CHoCH/BOS event channels. V1 therefore treats 1H/4H strictly as causal context, requires native closed 15M CHoCH→BOS, then requires a native 5M/15M trigger at or after the 15M BOS. It does not reconstruct missing HTF structure, fetch market data, use outcome feedback, or bypass Entry Planner evidence.

`P4_SHADOW_INTAKE_REVIEWABLE` remains research-only, is not canonical READY, and grants no order permission. P5 Rise Profile remains blocked until natural P4 reviewable evidence is observed and reviewed.

See [`docs/SPOT_V4_P3_P4_SHADOW_INTAKE_V1.md`](docs/SPOT_V4_P3_P4_SHADOW_INTAKE_V1.md), [`docs/SPOT_V4_SWING_TIMING_ADAPTER_V1.md`](docs/SPOT_V4_SWING_TIMING_ADAPTER_V1.md), [`docs/SPOT_V4_P4_OBSERVABILITY_ACCEPTANCE_V1.md`](docs/SPOT_V4_P4_OBSERVABILITY_ACCEPTANCE_V1.md), [`docs/SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1.md`](docs/SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1.md) and [`docs/SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1_DEPLOY_20260910.md`](docs/SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1_DEPLOY_20260910.md).

Historical replay and same-cohort diagnostics are evidence inputs, not permission to silently change the active PAPER strategy.

## Current evaluation discipline

Live-money evaluation goals remain evidence gates, not guarantees:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

## Spot V4 signal planes

Spot V4 keeps research evidence and canonical READY as separate producer contracts:

```text
BOTTRADE-SPOT
  Signal Plan
    ├─ RESEARCH SIGNAL  -> SIMULATE only
    └─ CANONICAL READY  -> existing execution intake contract

BOTTRADE-EXECUTE
  policy/routing owner
    ├─ SIMULATE
    └─ SANDBOX -> BINANCE_DEMO | BINANCE_TESTNET

LIVE -> HARD BLOCK
```

The producer owns signal geometry/eligibility; final exchange execution permission remains downstream. V5 Telegram presentation does not alter this boundary.

See [`docs/SPOT_V4_SIGNAL_PLANES_V1.md`](docs/SPOT_V4_SIGNAL_PLANES_V1.md).

### Durable Research Feed V2

The current durable research boundary is producer-owned:

```text
P4F frozen
  -> SPOT_V4_RESEARCH_SIGNAL_ADAPTER_V2
  -> /mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json
  -> BOTTRADE-EXECUTE read-only consumer
```

`BOTTRADE-EXECUTE` must not parse `paper/frozen/P4F-*.json`, execute BS exporter code, or depend on a versioned `/home/coin_screener_v*` path. The feed is atomic, causal/pre-outcome, SIMULATE-only, and includes `producer_git_sha`, `source_contract_version`, `adapter_version`, `generated_at`, and `latest_signal_at` provenance.

The forward-evidence cutover remains `2026-09-09T05:52:09.803520Z`. Incompatible producer changes require a new major contract and staged dual-publish/consumer migration; in-place incompatible mutation of V2 is forbidden.

The publisher runs as an independent BS-owned one-minute systemd timer. Publisher code and configuration live under `/mnt/spot/research/publisher`, while the stable feed remains under `/mnt/spot/research/contracts`. Publisher failure is isolated from strategy/Telegram lifecycle; downstream BE detects stale data and fails closed instead of forcing BS trading-plane failure.

The producer-side access contract grants the dedicated `bottrade-execute` service user **traverse-only** (`--x`) ACL on `/mnt/spot` so it can reach the stable contract path. `/mnt/spot` is not made world-readable, BE receives no write permission anywhere under the producer tree, and `/mnt/spot/research/contracts` remains a read-only consumer boundary. This ACL is part of publisher deployment persistence and does not change strategy, READY, Telegram, order, Live, or Futures behavior.

See [`docs/SPOT_V4_RESEARCH_SIGNAL_FEED_V2.md`](docs/SPOT_V4_RESEARCH_SIGNAL_FEED_V2.md).

## Runtime / deployment discipline

Current paths:

```text
/home/coin_screener_v4_0_0_rc1_1   active frozen V4 runtime
/home/coin_screener_v4_0_0_rc1     rollback history
/home/coin_screener_v3_3_35_package historical evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext                       staging/replay/tmp
/mnt/spot/backup                    retained config/evidence/release backups
/mnt/spot/research/publisher        stable BS publisher code/config
/mnt/spot/research/contracts        stable producer-owned research contracts
```

A presentation-only deployment may preserve the existing strategy cohort only when tests and deployment evidence explicitly prove:

```text
STRATEGY_CHANGE=NO
COHORT_RESET=NO
LIVE_ORDER_CHANGE=NO
```

Never use a blind `git pull` as the deployment contract. Use the reviewed exact SHA, verify file/runtime hash parity, and retain a deployment receipt.

## Documentation and governance

Current operational references:

- [`RELEASE_MANIFEST.md`](RELEASE_MANIFEST.md)
- [`CHANGELOG.md`](CHANGELOG.md)
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/SPOT_V4_0_0_UPGRADE_PLAN.md`](docs/SPOT_V4_0_0_UPGRADE_PLAN.md)
- [`docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md)
- [`docs/SPOT_V4_RESEARCH_SIGNAL_FEED_V2.md`](docs/SPOT_V4_RESEARCH_SIGNAL_FEED_V2.md)
- [`docs/SPOT_V4_P3_P4_SHADOW_INTAKE_V1.md`](docs/SPOT_V4_P3_P4_SHADOW_INTAKE_V1.md)
- [`docs/SPOT_V4_SWING_TIMING_ADAPTER_V1.md`](docs/SPOT_V4_SWING_TIMING_ADAPTER_V1.md)
- [`docs/SPOT_V4_P4_OBSERVABILITY_ACCEPTANCE_V1.md`](docs/SPOT_V4_P4_OBSERVABILITY_ACCEPTANCE_V1.md)
- [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md)
- [`docs/SPOT_STORAGE_LAYOUT_V1.md`](docs/SPOT_STORAGE_LAYOUT_V1.md)

A material change is complete only when implementation, regression tests, synchronized documentation, exact SHA and operational deployment evidence agree.

### Stable Research Settlement Feed V1

Post-entry evidence is published through a second producer-owned contract and is never inserted into the causal pre-entry V2 feed:

```text
paper/frozen/P4F-*.json + paper/settlements/P4F-*.json
  -> SPOT_V4_RESEARCH_SETTLEMENT_ADAPTER_V1
  -> /mnt/spot/research/contracts/spot_v4_research_settlement_feed_v1.json
  -> BOTTRADE-EXECUTE read-only settlement consumer
```

Only finalized, scored, resolved post-cutover outcomes are published. BS owns the internal snapshot join and validates the frozen-source fingerprint before publication. BE must consume the stable contract rather than parse `paper/settlements` or `paper/frozen`. Research Feed V2 remains pre-outcome and its content/hash must not be changed by settlement publication.

The public settlement contract carries stable signal/generation identity plus bounded outcome metrics required by downstream research promotion (`TP1_PLUS`, `STOP_BEFORE_TP1`, direct-SL flag, canonical reference R, gross/net return and resolution timestamps). It remains `execution_effect=NONE`, non-canonical, and grants no order, Live, or Futures authority.

See [`docs/SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1.md`](docs/SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1.md).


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


### SPOT_V4_FINAL_SIGNAL_TELEGRAM_DRYRUN_V1\n\nResearch downstream scaffold: natural P4 reviewable route → Final Signal Contract V1 → Telegram dry-run preview. The path is shadow-only (, , ). With no natural P4 reviewable route it remains . P8/P12/P14 fields remain explicitly unavailable until their own promotion gates are satisfied.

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

## P2/P3 deterministic ownership + native forward provenance repair — 2026-09-12

Source candidate `SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2` preserves the frozen promotion registry and resolves only explicitly compatible promotable continuation overlaps using static, outcome-blind ownership precedence. Unknown, contradictory, unranked, and non-promotable routes remain fail-closed.

`SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1` is forward-only after an explicit activation watermark. It requires native closed 15M CHoCH -> closed 15M BOS -> native 5M refinement before freezing immutable research provenance. It does not backfill pre-activation routes, does not reconstruct historical structure, and never grants canonical READY authority.

`SPOT_V4_CAUSAL_PROVENANCE_GATE_V1` remains the external P3 model contract; the V1.1 compatibility runner accepts Arbitrator V2 only after schema/safety validation. P4 thresholds and cohorts are unchanged. This repair is now deployed in research/shadow from exact merged Git SHA `f303e5900b552d9ff94ef5e3babc58c76fe538e4`. Activation watermark is `2026-09-12T09:03:28Z`; runtime blob parity, autonomous scheduler cycles, P3 V1.1 compatibility, and P3→P4 intake integrity were verified. Canonical READY, PAPER execution, Telegram, and LIVE behavior remain unchanged.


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


## Incremental PAPER Owner MTF Requalification Parity Repair — 2026-09-13

**Status: HOLD / NOT PROMOTED.** The active RC1.1 `FULL_SELECTED_UNIVERSE` incremental PAPER owner was found to bypass the already-deployed `SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1`. Fresh generations therefore could be evaluated without the same causal trigger/target-aware geometry requalification used by the legacy rearm owner. The source repair applies the existing bridge before `SPOT_V4_GENERATION_REARM_V2`; support maturity, structural risk/SL, SMC, freshness, CVD and anti-chase remain final gates. No direct MTF-to-READY authority and no live-order capability are added. See `docs/SPOT_V4_POST_TERMINAL_INCREMENTAL_OWNER_MTF_BRIDGE_V1.md`.
## 2026-09-14 — Macro Scalp Qualification + Invalidation V2

Status: `HOLD / NOT PROMOTED`. `MACRO_SCALP_V1` candidate policy is repaired so CURRENT_PRICE READY requires causal 15m setup CHoCH→BOS, mature support, and risk measured against the setup BOS thesis anchor rather than a tighter micro execution stop. CTSI and LSK are frozen regression fixtures. Existing 2% Macro Scalp risk cap, dynamic room model, Continuation V4 behavior and live-order block remain unchanged. Targeted tests: 28/28 PASS; broader related regression: 77/77 PASS. See `docs/SPOT_V4_MACRO_SCALP_QUALIFICATION_INVALIDATION_V2.md`.\n\n<!-- SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1_20260914 -->
## Wave1 Canonical Qualification V1 — 2026-09-14

Wave1 introduces a fail-closed PAPER-only P12/P13 path for `FAST_MOMENTUM` and `MEDIUM_MOMENTUM`. Natural P4 reviewable evidence must pass P4 Acceptance, exact native Rise Profile V3 identity, and complete trade-plan checks before a `CANONICAL READY PAPER` contract can exist. Current-generation no-edge/weak Rise Profile states are soft blockers only; a fresh `signal_id` can requalify from fresh causal evidence. LIVE remains hard-blocked and BE authority is unchanged. See `docs/SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1.md`.

<!-- SPOT_V4_WAVE1_UPSTREAM_WAIT_TAXONOMY_V1_20260914 -->
### Wave1 upstream WAIT taxonomy

Wave1 P12 treats an upstream P4 route that is still `UPSTREAM_BLOCKED` as `WAIT`, even when generation/provenance identity is not yet available. Complete causal identity remains mandatory after P4 marks the route reviewable. The deployed PAPER-only scheduler follows the existing `sentinelx` research owner at +140s/+150s; LIVE and BE authority remain unchanged.


<!-- SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1_20260914 -->
### P4 historical causal replay

A read-only historical replay audits exact stored `detection_id/signal_id` evidence through the current P3/P4 contracts. It freezes the first safe Arbitrator V2 owner observation, forbids owner backfill after a generation decision, never reconstructs missing CHoCH/BOS/trigger state, and strips outcome fields from selection. Initial strict replay has 0 P4-reviewable routes because 11/12 historical owner routes lack an exact signal/provenance artifact and the sole exact join is P3-incomplete; a separate 47-signal structural cohort has 9 P3 passes. This is diagnostic evidence only, not canonical READY authority. See `docs/SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1.md`.

<!-- SPOT_V4_OWNER_CONTINUITY_V12_20260914 -->
### Strategy owner continuity V1.2

The Strategy Matrix native-provenance owner now separates immutable opportunity ownership from the transient `latest.json` P2 snapshot. Registrations created after a new explicit persistence watermark may continue causal 15M-primary/5M-refinement observation when the same detection drops out of the later snapshot. Current-P2 identity always wins; identity drift fails closed; older registrations cannot be revived. This closes owner→native-provenance continuity without changing P3/P4 qualification thresholds or execution authority. See `docs/SPOT_V4_STRATEGY_OWNER_CONTINUITY_V1_2.md`.

<!-- SPOT_V4_TP1_ROOM_DECOUPLING_V1_20260915 -->
## Spot V4 TP1 / resistance-room decoupling V1 — 2026-09-15

Corrected BS semantics: the hard 4% requirement is **TP1 distance from entry**, not minimum distance to nearest resistance. Finite resistance room is now observational context; only `INSIDE_ACTIVE_RESISTANCE` remains the S/R room hard block. TP1 >=4%, RR, risk cap, structural invalidation and anti-chase remain enforced. Exact historical replay with pinned freezer/planner dependencies: QTUM/C98/CELR become signal-time geometry/planner complete with TP1 >=4%; ZIL remains geometry-blocked inside active resistance. Planner Evidence Refresh V1.2 propagates that geometry blocker fail-closed and exact-joins P4 by detection/signal/provenance/cutoff while preserving baseline plans. No BE or Binance order change; LIVE remains hard-blocked. See `docs/SPOT_V4_TP1_ROOM_DECOUPLING_V1.md`.

## Crypto-only Spot universe gate V2

SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V2_TELEGRAM enforces crypto-only
eligibility before BS analysis and before Telegram lifecycle routing.

The exclusion set contains 75 exact Binance bStocks plus PAXG, XAUT,
existing stablecoins and benchmark proxies.

Classification uses exact base-asset membership. It does not use a suffix-B
heuristic. ARB and MUBARAK remain valid crypto controls.

Post-hotfix evidence: three fresh discovery runs produced zero excluded hits,
and 22 fresh Telegram lifecycle sends produced zero excluded-asset leaks.

Strategy Matrix, entry/exit policy, BE and LIVE-order semantics are unchanged.

<!-- SPOT_V4_REARM_POLICY_PARITY_V1_20260916 -->
## Rearm / Requalification Policy Parity V1 — 2026-09-16

Fresh-generation Rearm and MTF requalification now share the current Planner/Promotion room semantics: finite resistance distance is observational, while `INSIDE_ACTIVE_RESISTANCE` remains the structural hard block. Historical blocked generations are never revived; fresh generation identity, causal freshness, support/risk/stop/SMC/anti-chase/CVD checks remain mandatory. Canonical READY and BE/live-order authority are unchanged. See `docs/SPOT_V4_REARM_POLICY_PARITY_V1.md`.

### Fresh Generation Clearance Observer V1

A research-only observer now tracks what happens after a causal `INSIDE_ACTIVE_RESISTANCE` blocker. It joins immutable blocker provenance to natural generation checkpoints, verifies exact-zone break/retest with closed candles, and exposes remaining fresh-generation blockers. A deployment watermark prevents pre-cutover evidence from entering the forward cohort. It has no READY/PAPER/Telegram/live-order/BE authority.

## Crypto-only Spot universe gate V3 — READY Telegram

`SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V3_READY_TELEGRAM` extends the exact crypto-only boundary to the Multi-Strategy Paper `SIAP ENTRY` producer and Telegram lifecycle transport. Excluded assets are rejected before signal freeze/geometry, skipped during stored lifecycle settlement/retry, and fail closed again at the final Telegram dispatcher. Runtime verification after cutover observed zero new excluded signals and zero excluded READY Telegram deliveries. No Strategy Matrix, entry/exit, BE, or LIVE-order semantics changed. See `docs/SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V3_READY_TELEGRAM.md`.
