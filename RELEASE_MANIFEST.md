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
| RC2 multi-generation replay V2 | `ACTIVE SHADOW / RESEARCH — timing alone insufficient for repair controls` |
| Generation-anchored invalidation forensic V1 | `ACTIVE SHADOW / RESEARCH` |
| Generation-anchored invalidation execution effect | `NONE` |

## Active paper strategy

`4.0.0-rc1-paper` remains the active paper strategy family. The active decision semantics are unchanged by the current forensic branch:

- V4-native discovery state;
- generation-scoped blocker ownership;
- fresh-generation rearm;
- fresh room recomputation with the 4% minimum preserved;
- current risk/stop, SMC, CVD, freshness and anti-chase validation;
- immutable pre-outcome paper freeze and V4-owned settlement.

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

## Current RC1 forensic evidence

Latest refreshed RC1 evidence:

```text
FROZEN                  = 19
TP1_FIRST               = 6
STOP_FIRST              = 11
WINDOW_OPEN             = 2
RESOLVED TP1/STOP       = 17
CANONICAL TP1 RATE      = 35.294118%
REPAIR CONTROLS         = 2
UNRESOLVED STOP CASES   = 9
```

The original `STOP_FIRST + original TP1 later` bucket is no longer assumed to represent one root cause.

## RC2 timing replay status

RC2 timing V1 was validated with documentation PASS, `38` targeted tests, `747` full regression tests, and zero frame errors, but converted no repair control to `TP1_FIRST`.

RC2 multi-generation V2 was validated at:

```text
218552cb9bca0d02d99cbaa07760c3d9a027aed2
```

with:

```text
DOCUMENTATION_SYNC = PASS
TARGETED_TESTS     = 51 passed
FULL_REGRESSION    = 760 passed
FRAME_ERRORS       = 0
```

It preserved all six RC1 winners with `WINNER_REGRESSION_STOP_COUNT=0`, but still converted neither original SNDK/ROBO repair control. The geometry drill-down showed that SNDK and ROBO should not be treated as the same failure class.

## ACTIVE SHADOW / RESEARCH — generation-anchored invalidation forensic V1

`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1` tests the next narrow correction:

```text
latest mature generation before RC1 READY
        ↓
latest point-in-time mature support geometry
from that same generation before RC1 READY
        ↓
identify frozen invalidation compressed above structural floor
        ↓
replacement invalid = min(frozen invalid, generation support invalid)
        ↓
preserve RC1 entry + canonical TP1
        ↓
enforce most conservative existing Main-mode risk cap
        ↓
ordered replay
```

The stop is not widened when same-generation point-in-time support is unavailable. Existing risk caps are not relaxed.

The lifecycle classifier also distinguishes:

```text
compressed stop + anchored replay TP1_FIRST
→ TIGHT_EXECUTION_REPAIR_CONFIRMED

structurally anchored stop + original TP1 later
+ fresh mature generation after STOP
→ VALID_STRUCTURAL_STOP_THEN_REARM
```

This prevents a valid structural stop from being rewritten into an artificially wider trade merely because a later generation recovered.

See [`docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md`](docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md).

## Not promoted / research only

```text
VOLUME_RATIO_GE_1_5_HARD_GATE          = HOLD / NOT PROMOTED
SUPPORT_15M_ONLY_HARD_PREFERENCE       = HOLD / NOT PROMOTED
RISK_CAP_CHANGE                        = HOLD / NOT PROMOTED
ROOM_THRESHOLD_CHANGE                  = HOLD / NOT PROMOTED
CHASE_THRESHOLD_TIGHTENING             = HOLD / NOT PROMOTED
EMA13_1M_3M_DIRECT_READY               = HOLD / NOT PROMOTED
RC2_FAST_ENTRY_POLICY_V1               = HOLD / INSUFFICIENT REPAIR EVIDENCE
RC2_MULTI_GENERATION_POLICY_V2         = RESEARCH / TIMING ALONE INSUFFICIENT
GENERATION_ANCHORED_INVALIDATION        = ACTIVE SHADOW / RESEARCH ONLY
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

The current forensic branch performs no cutover and no cohort reset.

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