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

## Strategy Matrix Promotion Registry + Arbitrator V1

**Status: DEPLOYED RESEARCH OBSERVER / NO CANONICAL READY AUTHORITY**

The Strategy Matrix partial-promotion program has completed P1/P2 as a research-only layer:

```text
P1 Promotion Registry       = PASS
P2 Strategy Arbitrator      = PASS
P2.1 Git ↔ runtime parity   = PASS
P2.2 autonomous observer    = PASS
P2.3 deployment receipt     = PASS
P2.4 PR / merge main        = PASS — PR #16 / main 0cba6211ab3e9d41246b28969078c38db53d5691
```

Reviewed promotion-candidate cells are `FAST_MOMENTUM`, `MEDIUM_MOMENTUM`, `MEDIUM_TREND_FOLLOWING`, and `SWING_MOMENTUM`. This status means downstream shadow-review eligibility only. It does not grant READY ownership.

The arbitrator is outcome-blind and fails closed on unknown cells, conflicting strategy families, or the same strategy family appearing in multiple lanes. The natural `TFUELUSDT` acceptance case matched `FAST_MOMENTUM + MEDIUM_MOMENTUM` and produced `LANE_CONFLICT_SHADOW` with no primary owner.

Controlled deployment provenance:

```text
OBSERVER_GIT_BLOB=3c6dfd48bd572dabdd86680ef481b2ce0a685bc8
RUNTIME_SHA256=f89f361f6617e96ada90d2b410b3554c4e0e5882247aac8686ca96b7eefac5f0
GIT_RUNTIME_BLOB_PARITY=PASS
AUTONOMOUS_CADENCE=5_MINUTES_WITH_FLOCK
EXECUTION_EFFECT=NONE
READY_ALLOWED=false
```

## P3 Causal Provenance Gate V1

**Status: DEPLOYED REPAIR / FORWARD ACCEPTANCE PENDING**

P3 is the mandatory fail-closed gate between P2 arbitration and P4 Entry Timing + Entry Planner. The 2026-09-10 live audit found that old native provenance could claim completeness while omitting `entry_trigger_at`; Macro Scalp rows also lacked `entry_trigger_type`.

The upstream serializer is now `SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1` schema `1.1.0`. It freezes `entry_trigger_at` at the already-causal caller trigger/acceptance boundary when no explicit timestamp is supplied, records `entry_trigger_at_source`, and never reconstructs a trigger from future candles or outcomes. Existing frozen paper signals are not backfilled.

P3 accepts schema `1.0.0` and `1.1.0`, but both must contain the same nine causal fields and satisfy:

```text
CHOCH < BOS <= ENTRY_TRIGGER <= PROVENANCE_DECISION <= GATE_OBSERVATION
```

Deployment evidence:

```text
SERIALIZER_GIT_BLOB=946436bb75b9ea80a6f6bef6605d122d3ac32d50
SERIALIZER_SHA256=f145a254199da36ff7bbdee4fd94a98a026209663aec62c7f1f339b181067509
GATE_GIT_BLOB=3f3d50fb7b2d1bb48f545e1f0744012332b09531
GATE_SHA256=c91b9b6f71d6d340169a89e4728bb84ec7c73ffee3012150d4aafc107b903dd2
GIT_RUNTIME_BLOB_PARITY=PASS
TARGETED_ASSERTIONS=21_PASS
EXISTING_AND_INTEGRATION_DIRECT_TESTS=14_PASS
POST_DEPLOY_PAPER_ERROR_COUNT=0
P3_SOURCE_INTEGRITY=PASS
P3_READY_ALLOWED=false
P3_EXECUTION_EFFECT=NONE
```

P3 runs autonomously every five minutes with `flock`, after P2. P3 remains incomplete until at least one naturally produced forward schema-1.1 sample passes. P4 has no production authority and P9 remains HOLD.

See `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1.md` and `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1_DEPLOY_20260910.md`.

## Presentation successor — V5

**Status: REVIEWED SOURCE / DEPLOY ONLY AFTER TEST + DOC GATES PASS**

```text
PRESENTATION_VERSION   = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT  = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION      = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL        = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
RUNTIME_PATCH          = SPOT_V4_RC1_TELEGRAM_MONITORING_CONTEXT_V5
```

V5 changes `🚀 PEMANTAUAN AWAL` presentation only. It adds immutable detection price/timestamp, latest observation, opportunity age, optional causal structure, and explicit missing-provenance display. `🔥 SIAP ENTRY` remains inherited from the existing canonical READY formatter.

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

## Active PAPER strategy

`4.0.0-rc1-paper` remains the active Spot PAPER strategy. P2/P3 research observers do not alter V4 discovery, bounded admission, generation/rearm, continuation acceptance, room, risk, SMC/CVD/freshness, anti-chase, canonical READY, settlement, or live-order safety.

## Current research state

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
STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1     = DEPLOYED RESEARCH OBSERVER
CAUSAL_PROVENANCE_GATE_V1                   = DEPLOYED / FORWARD ACCEPTANCE PENDING
DYNAMIC_HL_ACCEPTANCE_ACTIVE_POLICY         = HOLD / NOT PROMOTED
FINAL_TRIGGER_THRESHOLD_CHANGE              = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                        = BLOCKED
```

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

A Git commit does not mutate the frozen runtime. Activation requires exact-source deployment, runtime hash verification, and a retained receipt.

## Documentation ownership

Current source-of-truth documents include:

- `README.md`
- `CHANGELOG.md`
- `RELEASE_MANIFEST.md`
- `docs/ARCHITECTURE.md`
- `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`
- `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1.md`
- `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1_DEPLOY_20260910.md`
- `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`
- `docs/DOCUMENTATION_SYNC_POLICY.md`

No material change is complete until code, tests, documentation, exact SHA and deployment evidence agree.

## Spot V4 Signal Planes V1

The Signal Planes V1 source contract remains additive and unchanged. Research feed is simulation-only; canonical READY compatibility remains unchanged; Demo/Testnet/Live execution permission stays downstream in Bottrade-execute; Live remains hard-blocked.
