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
ROOM_CHANGE            = NO
SMC_CHANGE              = NO
ANTI_CHASE_CHANGE      = NO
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
RC1_ENTRY_TIMING_FORENSIC            = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1             = HOLD
RC2_MULTI_GENERATION_REPLAY_V2       = HOLD
GENERATION_ANCHORED_INVALIDATION_R1  = HOLD
FULL_PLAN_RECOMPUTE_R2               = HOLD
READY_DIRECTION_QUALITY_V1           = HOLD
EXECUTION_FAILURE_TAXONOMY_V1        = HOLD
FAIR_ADMISSION_SCHEDULER_SHADOW_V1   = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_FORENSIC_V3     = ACTIVE SHADOW / RESEARCH
DYNAMIC_HL_ACCEPTANCE_ACTIVE_POLICY  = HOLD / NOT PROMOTED
FINAL_TRIGGER_THRESHOLD_CHANGE       = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                 = BLOCKED
```

V5 presentation must not be interpreted as promotion of any of those research policies.

## Counter-BTC Expansion overlay research

**Status: ACTIVE SHADOW / RESEARCH CANDIDATE — NOT DEPLOYED**

`SPOT_V4_COUNTER_BTC_EXPANSION_OVERLAY_SHADOW_V1` is market/regime context only. It preserves the existing Strategy Matrix cell, Rise Profile `primary_profile`, Entry Planner ownership, canonical `MIN_ROOM_PCT=4.0`, canonical READY and execution boundaries.

Prospective subtypes are `ACTIVE_COUNTER_BTC_LEADER` and `BTC_PULLBACK_CONTINUATION`. They do not select entry type, SL, targets or canonical eligibility.

Research-plane envelope:

```text
signal_plane=RESEARCH
signal_eligibility=RESEARCH
execution_mode_eligibility=[SIMULATE]
execution_effect=NONE
canonical_execution_eligible=false
```

Corrected 2026-09-10 same-cohort replay uses `lanes.FILTERED_EARLY_ENTRY.eligible=true`: 37 eligible rows, 13 strict BTC-down, 10 terminal, 4 terminal MFE >=4%. The current hypothesis selects those four terminal >=4% rows on the same forensic cohort, so this is not validated forward WR. No selected terminal row reached >=8%.

Prospective activation has not occurred. Any future activation requires an exact reviewed SHA, a new forward watermark, immutable outcome-free registrations, no historical backfill, documentation/regression PASS and retained operational evidence. Existing Rise Profile forward cohorts must not be reset or backfilled.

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
```

A Git commit does not mutate the frozen runtime. V5 activation requires exact-SHA deployment and runtime hash verification.

## Documentation ownership

Current source-of-truth documents for V5:

- `README.md`
- `CHANGELOG.md`
- `RELEASE_MANIFEST.md`
- `docs/ARCHITECTURE.md`
- `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`
- `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`
- `docs/DOCUMENTATION_SYNC_POLICY.md`

Counter-BTC research also uses `docs/SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1.md` as its feature-specific research contract.

No production deployment is complete until code, tests, documentation, exact SHA and deployment evidence agree.

## Spot V4 Signal Planes V1

The Signal Planes V1 source contract remains additive and unchanged by V5. Research feed is simulation-only; canonical READY compatibility remains unchanged; Demo/Testnet/Live execution permission stays downstream in Bottrade-execute; Live remains hard-blocked.
