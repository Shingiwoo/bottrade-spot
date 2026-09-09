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
| Discovery owner | V4 |
| WATCH / ARMED owner | V4 |
| Canonical paper READY owner | V4 |
| Telegram owner | V4 |
| Settlement / cohort owner | V4 paper ledger |
| v3.3.35 new decision owner | Disabled / historical |
| Presentation contract | `INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1` |
| Presentation version | `HM_TELEGRAM_INDONESIAN_SIMPLE_V4` |
| Strict firewall | `HM_TELEGRAM_STRICT_SIMPLE_V5_R1` |
| Strategy change from RC1 to RC1.1 | No |
| Cohort reset from RC1 to RC1.1 | No |
| Entry timing forensic | `ACTIVE SHADOW / RESEARCH` |
| RC2 fast-entry replay V1 | `HOLD / insufficient repair evidence` |
| RC2 multi-generation replay V2 | `HOLD / timing alone insufficient` |
| Generation-anchored invalidation R1 | `HOLD / RR-corrected stop widening insufficient` |
| Full-plan recompute R2 | `HOLD / geometry not discriminative` |
| READY direction-quality forensic V1 | `HOLD / no clean pre-READY discriminator` |
| THETA direction holdout | `HOLD / not caught by frozen clean rules` |
| Execution-failure taxonomy V1 | `HOLD / timing evidence non-discriminative` |
| Fair admission scheduler shadow V1 | `ACTIVE SHADOW / RESEARCH` |
| Fair admission shadow execution effect | `NONE` |
| Promotion bottleneck forensic V3 | `ACTIVE SHADOW / RESEARCH — FORENSIC ONLY` |
| Promotion bottleneck V3 execution effect | `NONE` |

## Active paper strategy

`4.0.0-rc1-paper` remains the active paper strategy family. The current research branch does not change generation/rearm, risk, room, SMC, CVD/freshness, anti-chase, paper settlement, Telegram ownership, or live-order safety. The fair-admission scheduler is selection-only research and is not installed as the active paper scheduler. Promotion Bottleneck Forensic V3 is read-only replay tooling and does not replace the running persistent-acceptance implementation.

## Active presentation

RC1.1 remains a presentation-only runtime patch. The approved Telegram contract remains:

```text
🚀 PEMANTAUAN AWAL
  🔵 MENUNGGU TRIGGER
  🟠 MENUNGGU KONFIRMASI

🔥 SIAP ENTRY #<SIGNAL_ID>

⚙️ SISTEM
```

`🔥 SIAP ENTRY` remains PAPER-only.

## Latest RC1 forensic evidence

Validated Direction Quality V1 discovery cohort:

```text
AUDITED PRIMARY          = 14
TP1 WINNER CONTROLS      = 10
DIRECTION FAIL CONTROLS  = 4
FEATURE FLAGS            = 23
CANDIDATE RULES          = 15
ZERO-WINNER-DAMAGE RULES = 5
BEST CLEAN REJECTION     = 1 / 4
RESEARCH VERDICT         = NO_CLEAN_PRE_READY_DIRECTION_DISCRIMINATOR_IN_V1
FRAME ERRORS             = 0
```

A later refresh matured THETA into a fifth direction-failure control. THETA was not caught by any of the five frozen zero-winner-damage rules. Execution Failure Taxonomy V1 then found earlier lower-timeframe timing evidence in all nine taxonomy rows, including three mature partial-recovery cases, so earlier timing alone is not a useful successor rule.

## Admission-latency evidence

`SPOT_V4_ADMISSION_LATENCY_FORENSIC_V1` identified a separate pre-evaluation bottleneck.

```text
EPISODE_COUNT = 6869

MOVERS >= +4%
  count                    = 2000
  evaluated before +4%     = 682
  evaluated after +4%      = 447
  no V4 event              = 871
  V4 READY before +4%      = 62
  no V4 READY              = 1810
  event latency p50        = 212.93 min
  event latency p90        = 949.24 min

MOVERS >= +12%
  count                    = 491
  evaluated before +4%     = 227
  evaluated after +4%      = 173
  no V4 event              = 91
  V4 READY before +4%      = 12

MOVERS >= +20%
  count                    = 229
  evaluated before +4%     = 122
  evaluated after +4%      = 94
  no V4 event              = 13
  V4 READY before +4%      = 6
  time to +4% p25          = 75.11 min
```

These are overlapping tracker episodes and are not independent trade samples. They are used to diagnose admission timing, not to claim win rate.

The active RC1 selector uses legacy WATCH/ARMED stage rank as the first bounded-budget priority key even though WATCH/ARMED is not formally required for V4 universe eligibility. Under universe pressure this can create de-facto starvation for newly discovered symbols.

## ACTIVE SHADOW / RESEARCH — fair admission scheduler V1

`SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1` compares the current top-60 priority selection with a same-budget fair selector.

```text
MAX_SYMBOLS                   = 60
CADENCE                       = 5 minutes
TARGET_FAIR_COVERAGE          = 75 minutes
ADDITIONAL_MARKET_DATA_CALLS  = 0
READY_CREATED                 = 0
PAPER_STATE_MUTATED           = false
```

Fair slots are calculated adaptively:

```text
ceil(active_pool_count * cadence / target_coverage_minutes)
```

At the observed `474` active-symbol pressure this yields `32 fair + 28 priority` slots. This is research-only and does not modify the active RC1 scheduler.

See [`docs/SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1.md`](docs/SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1.md).

## ACTIVE SHADOW / RESEARCH — promotion bottleneck forensic V3

`SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3` is a read-only point-in-time comparator for the post-admission maturation bottleneck. It does not mutate the active V4 collector.

It freezes the cohort to:

```text
PRIMARY FALSE NEGATIVE = TUT / RED / LA / XAI
MIXED CONTROLS         = ACE / EDEN / GPS
ROOM CONTROL           = ONG
LATE-READY CONTROL     = OPN
```

H1 compares the current static original-generation higher-low acceptance path against dynamic higher-low recomputation on every closed 5M candle. H2 decomposes final trigger confirmation into higher-low, persistent acceptance, volume acceleration, and local chase. Room remains 4%; risk, support maturity, SMC, anti-chase, and trigger thresholds remain unchanged.

No causal conclusion or strategy promotion is recorded until exact-SHA VPS tests and replay output are supplied.

See [`docs/SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md`](docs/SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md).

## Generation-anchored invalidation R1 result

RR-corrected R1 was validated at:

```text
6ded99fd66a79d3a713f0aa11011485d8fb1f45a
DOCUMENTATION_SYNC = PASS
TARGETED_TESTS     = 71 passed
FULL_REGRESSION    = 780 passed
FRAME_ERRORS       = 0
WINNER_REGRESSION  = 0
```

Observed compressed controls:

```text
SNDK anchored RR  = 1.649566 < 2.0
PLUME anchored RR = 1.554913 < 2.0
```

Therefore stop widening while preserving the old TP1 is not a valid successor policy. Both compressed controls correctly became `COUNTERFACTUAL_NOT_READY` under the existing 2R contract.

ROBO remained `VALID_STRUCTURAL_STOP_THEN_REARM`; a valid structural stop must not be rewritten into a wider first trade solely because a later fresh generation recovered.

## HOLD / RESEARCH HISTORY — full-plan recompute R2

R2 was not discriminative: SNDK could be repaired while PLUME passed the same full-plan gates and still remained `STOP_FIRST`. Therefore R2 is not promoted as canonical READY policy.

See [`docs/SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2.md`](docs/SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2.md).

## Not promoted / research only

```text
VOLUME_RATIO_GE_1_5_HARD_GATE          = HOLD / NOT PROMOTED
SUPPORT_15M_ONLY_HARD_PREFERENCE       = HOLD / NOT PROMOTED
RISK_CAP_CHANGE                        = HOLD / NOT PROMOTED
RR_THRESHOLD_CHANGE                    = HOLD / NOT PROMOTED
ROOM_THRESHOLD_CHANGE                  = HOLD / NOT PROMOTED
CHASE_THRESHOLD_TIGHTENING             = HOLD / NOT PROMOTED
EMA13_1M_3M_DIRECT_READY               = HOLD / NOT PROMOTED
RC2_FAST_ENTRY_POLICY_V1               = HOLD / INSUFFICIENT REPAIR EVIDENCE
RC2_MULTI_GENERATION_POLICY_V2         = HOLD / TIMING ALONE INSUFFICIENT
GENERATION_ANCHORED_STOP_WIDEN_ONLY    = HOLD / RR FAIL-CLOSED
FULL_PLAN_RECOMPUTE_R2                 = HOLD / GEOMETRY NOT DISCRIMINATIVE
READY_DIRECTION_QUALITY_V1             = HOLD / NO CLEAN DISCRIMINATOR
EXECUTION_FAILURE_TAXONOMY_V1          = HOLD / TIMING NON-DISCRIMINATIVE
FAIR_ADMISSION_SCHEDULER_SHADOW_V1     = ACTIVE SHADOW / RESEARCH ONLY
PROMOTION_BOTTLENECK_FORENSIC_V3       = ACTIVE SHADOW / RESEARCH ONLY
DYNAMIC_HL_ACCEPTANCE_ACTIVE_POLICY    = HOLD / NOT PROMOTED
FINAL_TRIGGER_THRESHOLD_CHANGE         = HOLD / NOT PROMOTED
MARKET_INTELLIGENCE_READY_GATE         = HOLD / NOT PROMOTED
ADAPTIVE_TARGET_EXECUTION_CHANGE       = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                   = BLOCKED
```

## Live-promotion gates

Live execution remains blocked. Current evaluation gates remain:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

A narrow PAPER successor may be prepared before those live-money thresholds only when a structural correction is demonstrated without using future outcome in decision selection and without regressing current winners.

## Cutover chronology

```text
2026-08-13T08:08:14Z
v3.3.35 new decision ownership -> disabled
V4 RC1 -> discovery / WATCH / ARMED / paper READY / Telegram / settlement owner

2026-08-13T09:53:46Z
runtime patch -> 4.0.0-rc1.1-paper
strategy      -> remains 4.0.0-rc1-paper
cohort clock  -> remains 2026-08-13T08:08:14Z
```

The current fair-admission and promotion-bottleneck research branches perform no cutover and no cohort reset.

## Runtime / storage

```text
/home/coin_screener_v4_0_0_rc1_1   ACTIVE frozen runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 runtime / rollback history
/home/coin_screener_v3_3_35_package historical acceptance/evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext      temporary staging/replay/tmp
/mnt/spot/backup   retained rollback/config/audit/release evidence
```

Fair-admission and Promotion Bottleneck V3 research artifacts belong under `/mnt/spot/ext/replay` and do not touch active runtime paper state.

## Documentation policy

Every material Spot repair or feature must update `CHANGELOG.md`, evaluate/update `README.md` and this release manifest, and synchronize all affected domain documentation in the same branch/PR before deployment.

See [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md).

## Spot V4 Signal Planes V1 — source contract

<!-- SPOT_V4_SIGNAL_PLANES_V1_SYNC_2026_09_09 -->

- Research adapter: `scripts/spot_v4_research_signal_feed_v1.py`
- Research model/schema: `SPOT_V4_RESEARCH_SIGNAL_FEED_V1` / `1.0.0`
- Research eligibility: `SIMULATE` only; `execution_effect=NONE`
- Canonical READY adapter: unchanged `SPOT_V4_CANONICAL_READY_FEED_ADAPTER_P4_V1` / `1.2.0`
- Runtime activation: NO
- Binance order activation: NO
- Live: HARD BLOCKED
- Futures: unchanged

## Spot Opportunity Recall / Persistent Opportunity V1 — research contract

<!-- SPOT_OPPORTUNITY_RECALL_V1_SYNC_2026_09_09 -->

- Dataset: `scripts/spot_v4_opportunity_recall_dataset_v1.py`
- Runtime adapter: `scripts/spot_v4_opportunity_recall_runtime_adapter_v1.py`
- Phase-1 gate: `scripts/spot_v4_opportunity_recall_acceptance_v1.py`
- Persistent FSM: `scripts/spot_v4_persistent_opportunity_engine_v1.py`
- Stateful runner: `scripts/spot_v4_persistent_opportunity_shadow_runner_v1.py`
- Phase-1 real-runtime acceptance: PASS with one explicitly quarantined legacy AMP join defect
- VET 13→19 Aug delayed-ignition fixture: locked
- Runtime activation as canonical owner: NO
- READY / strategy / paper / Telegram / live-order mutation: NO

