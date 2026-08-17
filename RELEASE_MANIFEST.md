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
| Full-plan recompute R2 | `ACTIVE SHADOW / RESEARCH` |
| Full-plan R2 execution effect | `NONE` |

## Active paper strategy

`4.0.0-rc1-paper` remains the active paper strategy family. The current research branch does not change discovery, generation/rearm, risk, room, SMC, CVD/freshness, anti-chase, paper settlement, Telegram ownership, or live-order safety.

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

Latest validated refresh before R2 preparation:

```text
FROZEN / AUDITED        = 27
TP1_FIRST               = 10
STOP_FIRST              = 17
CANONICAL TP1 RATE      = 37.037037%
REPAIR CANDIDATES       = 6
DIRECTION FAIL CANDIDATE= 4
COMPLETE STOP WINDOWS   = 11
FRAME ERRORS            = 0
```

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

## ACTIVE SHADOW / RESEARCH — full-plan recompute R2

`SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2` evaluates only compressed-stop controls and recomputes the complete point-in-time plan:

```text
same-generation support invalidation
        ↓
TP1 = max(existing 4% floor, existing 2R floor)
        ↓
existing target cap
        ↓
recomputed TP1 must fit nearest-resistance room
        ↓
existing risk cap + SMC + frame freshness + anti-chase
        ↓
COUNTERFACTUAL_READY / COUNTERFACTUAL_NOT_READY
```

Historical live-book state is not reconstructed. Market-guard evidence is inherited only from the already-frozen RC1 READY at the same timestamp and remains explicitly non-exact for live-book replay.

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
FULL_PLAN_RECOMPUTE_R2                 = ACTIVE SHADOW / RESEARCH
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

The current R2 branch performs no cutover and no cohort reset.

## Runtime / storage

```text
/home/coin_screener_v4_0_0_rc1_1   ACTIVE frozen runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 runtime / rollback history
/home/coin_screener_v3_3_35_package historical acceptance/evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext      temporary staging/replay/tmp
/mnt/spot/backup   retained rollback/config/audit/release evidence
```

Research reports belong under `/mnt/spot/ext/replay` until intentionally retained.

## Documentation policy

Every material Spot repair or feature must update `CHANGELOG.md`, evaluate/update `README.md` and this release manifest, and synchronize all affected domain documentation in the same branch/PR before deployment.

See [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md).
