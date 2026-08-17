# RELEASE MANIFEST — SPOT V4 RC1 Current Operational State

| Domain | Current state |
|---|---|
| Runtime patch | `4.0.0-rc1.1-paper` |
| Strategy version | `4.0.0-rc1-paper` |
| Active runtime | `/home/coin_screener_v4_0_0_rc1_1` |
| Frozen runtime source SHA | `851e6ed825f59e2dd470e81956a220a84fe9269d` |
| Strategy cohort cutover | `2026-08-13T08:08:14Z` |
| Presentation cutover | `2026-08-13T09:53:46Z` |
| Execution mode | Paper only |
| Live order access | Hard-blocked |
| Discovery / WATCH / ARMED / READY owner | V4 |
| Telegram owner | V4 |
| Settlement owner | V4 paper ledger |
| Presentation contract | `INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1` |
| RC2 fast-entry V1 | `HOLD / insufficient repair evidence` |
| RC2 multi-generation V2 | `RESEARCH / timing alone insufficient` |
| Anchored invalidation V1 | `RESEARCH / structural diagnosis retained; promotion verdict superseded` |
| Anchored invalidation V1 R1 | `ACTIVE SHADOW / RESEARCH — RR fail-closed correction` |
| Strategy change from research branches | `NO` |
| Cohort reset from research branches | `NO` |

## Active PAPER strategy

`4.0.0-rc1-paper` remains the active Spot paper decision owner. Current research branches do not modify canonical READY, paper execution, Telegram ownership, or live-order safety.

Active invariants include:

```text
MIN_ROOM_PCT     = 4.0
MIN_RR           = 2.0
LIVE_TRADING     = false
BLOCK_LIVE_ORDER = true
```

## Latest RC1 cohort refresh

2026-08-17 evidence:

```text
FROZEN / AUDITED                         = 27
TP1_FIRST                                = 10
STOP_FIRST                               = 17
CANONICAL_TP1_RATE_PCT                   = 37.037037
REPAIR_LATE_OR_TIGHT_EXECUTION           = 6
DIRECTION_FAILURE_CANDIDATE              = 4
UNRESOLVED_DIRECTION_OR_EXECUTION        = 7
FRAME_OR_SYMBOL_ERROR_COUNT              = 0
```

## RC2 timing status

Multi-generation V2 on the refreshed cohort still produced zero repair conversions for its timing policies and zero winner-stop regressions. Timing alone is therefore not promoted.

## Generation-anchored invalidation V1 evidence

Validated V1 summary:

```text
AUDITED_COUNT                         = 27
COMPRESSED_STOP_COUNT                 = 2
TIGHT_EXECUTION_REPAIR_CONFIRMED      = 1
VALID_STRUCTURAL_STOP_THEN_REARM      = 4
BASELINE_WINNER_COUNT                 = 10
WINNER_REGRESSION_STOP_COUNT          = 0
FRAME_OR_SYMBOL_ERROR_COUNT           = 0
```

The structural separation remains useful:

```text
SNDK  -> compressed-stop candidate
ROBO  -> valid structural stop followed by fresh rearm
```

However V1 incorrectly allowed anchored plans to remain `COUNTERFACTUAL_READY` when preserved TP1 no longer met the existing RR minimum after widening the stop.

Observed controls:

```text
SNDK anchored RR TP1  = 1.649566
PLUME anchored RR TP1 = 1.554913
canonical minimum RR  = 2.0
```

Therefore V1's `PROMISING_ANCHORED_INVALIDATION_AND_STOP_REARM_SEPARATION` verdict cannot authorize successor PAPER preparation.

## Anchored invalidation V1 R1

`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1_R1` corrects only that eligibility defect:

```text
same-generation support anchor
        ↓
preserve baseline entry + canonical TP1
        ↓
existing risk cap PASS
        ↓
RR_TP1 >= 2.0 PASS
        ↓
otherwise COUNTERFACTUAL_NOT_READY
```

This prevents a historical stop from being "repaired" by silently accepting inferior reward:risk.

A later full-plan target/room recomputation is a separate research question. It must revalidate room, target cap, risk, RR, SMC, freshness and anti-chase point-in-time.

See [`docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md`](docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md).

## Not promoted / research only

```text
VOLUME_RATIO_GE_1_5_HARD_GATE          = HOLD / NOT PROMOTED
SUPPORT_15M_ONLY_HARD_PREFERENCE       = HOLD / NOT PROMOTED
RISK_CAP_CHANGE                        = HOLD / NOT PROMOTED
RR_THRESHOLD_CHANGE                    = HOLD / NOT PROMOTED
ROOM_THRESHOLD_CHANGE                  = HOLD / NOT PROMOTED
CHASE_THRESHOLD_TIGHTENING             = HOLD / NOT PROMOTED
EMA13_1M_3M_DIRECT_READY               = HOLD / NOT PROMOTED
RC2_FAST_ENTRY_POLICY                  = HOLD
GENERATION_ANCHORED_INVALIDATION       = HOLD / RR-CORRECTED EVIDENCE REQUIRED
MARKET_INTELLIGENCE_READY_GATE         = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                   = BLOCKED
```

## Live-promotion evaluation gates

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

These remain evaluation gates, not guarantees.

## Cutover chronology

```text
2026-08-13T08:08:14Z
V4 RC1 became discovery / WATCH / ARMED / PAPER READY / Telegram / settlement owner.

2026-08-13T09:53:46Z
runtime patch -> 4.0.0-rc1.1-paper
strategy      -> remains 4.0.0-rc1-paper
cohort clock  -> remains 2026-08-13T08:08:14Z
```

The current research branch performs no cutover and no cohort reset.

## Runtime / storage

```text
/home/coin_screener_v4_0_0_rc1_1   ACTIVE frozen runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 runtime / rollback history
/home/coin_screener_v3_3_35_package historical acceptance/evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext      temporary staging/replay/tmp
/mnt/spot/backup   retained rollback/config/audit/release evidence
```

## Documentation policy

Every material Spot repair or feature must update `CHANGELOG.md`, `README.md`, this release manifest, `docs/ARCHITECTURE.md`, `docs/SPOT_V4_0_0_UPGRADE_PLAN.md` when applicable, and the affected domain documentation in the same branch/PR.

See [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md).