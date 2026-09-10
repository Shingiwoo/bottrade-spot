# RELEASE MANIFEST — SPOT V4 RC1 Current Operational State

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

## Presentation successor — V5

**Status: REVIEWED SOURCE / DEPLOY ONLY AFTER TEST + DOC GATES PASS**

```text
PRESENTATION_VERSION   = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT  = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION      = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL        = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
RUNTIME_PATCH          = SPOT_V4_RC1_TELEGRAM_MONITORING_CONTEXT_V5
```

V5 changes `🚀 PEMANTAUAN AWAL` presentation only. It adds immutable detection price/time, latest observation/time, move, age, optional lifecycle/lane/strategy/profile, and causal CHoCH/BOS/trigger provenance only when present. `🔥 SIAP ENTRY` remains inherited from the existing canonical READY formatter.

Safety declaration:

```text
DOC_IMPACT             = MATERIAL
STRATEGY_CHANGE        = NO
READY_POLICY_CHANGE    = NO
COHORT_RESET           = NO
RISK_CHANGE            = NO
ROOM_CHANGE            = NO
SMC_CHANGE             = NO
ANTI_CHASE_CHANGE      = NO
PAPER_SETTLEMENT_CHANGE= NO
LIVE_ORDER_CHANGE      = NO
```

## Telegram route contract

```text
V4 WATCH / ARMED -> HM_EARLY_WATCH  -> 🚀 PEMANTAUAN AWAL
V4 READY         -> HM_SMC_CONFIRMED -> 🔥 SIAP ENTRY
SYSTEM           -> SYSTEM           -> ⚙️ SISTEM
```

Delivery remains one editable canonical message per coin/topic/episode with deduplication, debounce and delivery history. Telegram delivery timestamps remain delivery metadata and must not replace market detection timestamps.

## Active PAPER strategy

`4.0.0-rc1-paper` remains the active Spot PAPER strategy. Neither Telegram V5 nor research overlays alter V4 discovery, bounded admission, generation-scoped blocker ownership, fresh-generation rearm, continuation acceptance, minimum room, structural invalidation/risk, SMC/CVD/freshness, anti-chase, canonical READY, settlement or live-order safety.

## Current research state

```text
RC1_ENTRY_TIMING_FORENSIC            = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1             = HOLD
RC2_MULTI_GENERATION_REPLAY_V2       = HOLD
GENERATION_ANCHORED_INVALIDATION_R1  = HOLD
FULL_PLAN_RECOMPUTE_R2               = HOLD
READY_DIRECTION_QUALITY_V1           = HOLD
EXECUTION_FAILURE_TAXONOMY_V1        = HOLD
FAIR_ADMISSION_SCHEDULER_SHADOW_V1   = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_FORENSIC_V3     = ACTIVE SHADOW / RESEARCH
COUNTER_BTC_EXPANSION_OVERLAY_V1     = ACTIVE SHADOW / RESEARCH CANDIDATE / NOT DEPLOYED
DYNAMIC_HL_ACCEPTANCE_ACTIVE_POLICY  = HOLD / NOT PROMOTED
FINAL_TRIGGER_THRESHOLD_CHANGE       = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                 = BLOCKED
```

### Counter-BTC overlay ownership

`COUNTER_BTC_EXPANSION_OVERLAY_V1` is market/regime context only. It must preserve:

```text
Strategy Matrix cell                 = unchanged
Rise Profile primary_profile         = unchanged
Entry Planner ownership              = unchanged
active MIN_ROOM_PCT=4.0              = unchanged
canonical READY                      = unchanged
```

Prospective subtypes are `ACTIVE_COUNTER_BTC_LEADER` and `BTC_PULLBACK_CONTINUATION`. They do not select entry type, SL, targets or canonical eligibility.

Research-plane envelope remains:

```text
signal_plane=RESEARCH
signal_eligibility=RESEARCH
execution_mode_eligibility=[SIMULATE]
execution_effect=NONE
canonical_execution_eligible=false
```

Historical/same-cohort replay is diagnostic evidence only. A 2026-09-10 corrected replay using `lanes.FILTERED_EARLY_ENTRY.eligible=true` found 37 eligible rows, 13 strict BTC-down, 10 terminal, with 4 terminal rows reaching MFE >=4%. The current overlay hypothesis selects those four on the same forensic cohort, so this must not be reported as validated forward WR. No selected terminal row reached >=8%.

Prospective activation has **not** occurred. A future activation requires an exact reviewed SHA, new forward watermark, no historical backfill, immutable outcome-free registrations, documentation/regression PASS and retained operational evidence.

## Evaluation / live promotion

Live execution remains blocked. Existing goals remain evidence gates, not guarantees:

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
```

A Git commit does not mutate the frozen runtime. No Counter-BTC runtime cutover is represented by this manifest update.

## Spot V4 Signal Planes V1

Research feed is simulation-only; canonical READY compatibility remains unchanged; Demo/Testnet/Live execution permission stays downstream in Bottrade-execute; Live remains hard-blocked.

## Documentation ownership

Current source-of-truth documents include:

- `README.md`
- `CHANGELOG.md`
- `RELEASE_MANIFEST.md`
- `docs/ARCHITECTURE.md`
- `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`
- `docs/SPOT_V4_SIGNAL_PLANES_V1.md`
- `docs/SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1.md`
- `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`
- `docs/DOCUMENTATION_SYNC_POLICY.md`

No production deployment is complete until code, tests, documentation, exact SHA and deployment evidence agree.
