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

## Active paper strategy

`4.0.0-rc1-paper` is the active paper strategy family. Its material V4 correction is generation-scoped continuation/rearm semantics:

- V4-native discovery state;
- no v3.3.35 canonical READY dependency;
- recent V4 discoveries admitted to the bounded V4 rearm universe without requiring legacy WATCH/ARMED promotion;
- stable lineage/generation/plan identities;
- prior blocked generation does not permanently poison a fresh generation;
- fresh continuation/base/higher-low and EMA13 acceptance;
- fresh room recomputation while preserving the 4% minimum;
- current risk/stop, SMC, CVD, freshness and anti-chase validation;
- immutable pre-outcome paper freeze and V4-owned settlement.

## Active presentation

RC1.1 is a presentation-only runtime patch. It restores the already-approved compact Indonesian Telegram contract:

```text
🚀 PEMANTAUAN AWAL
  🔵 MENUNGGU TRIGGER
  🟠 MENUNGGU KONFIRMASI

🔥 SIAP ENTRY #<SIGNAL_ID>

⚙️ SISTEM
```

Meanings:

```text
🔵 MENUNGGU TRIGGER
Candidate is being monitored; entry trigger is not formed yet. No entry.

🟠 MENUNGGU KONFIRMASI
Structure is closer to valid but still lacks final confirmation. No entry yet.

🔥 SIAP ENTRY #<SIGNAL_ID>
Canonical READY contract is complete and eligible for PAPER TRADE only.
```

Internal generation/version/debug text must not leak into the user trading topic.

## Not promoted / research only

The following are not active hard strategy changes unless a successor version explicitly promotes them:

```text
VOLUME_RATIO_GE_1_5_HARD_GATE      = HOLD / NOT PROMOTED
SUPPORT_15M_ONLY_HARD_PREFERENCE   = HOLD / NOT PROMOTED
RISK_CAP_CHANGE                    = HOLD / NOT PROMOTED
ROOM_THRESHOLD_CHANGE              = HOLD / NOT PROMOTED
CHASE_THRESHOLD_TIGHTENING         = HOLD / NOT PROMOTED
ADAPTIVE_TARGET_EXECUTION_CHANGE   = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION               = BLOCKED
```

Research modules and same-cohort diagnostics must not be described as active paper policy unless a versioned promotion explicitly changes that contract.

## Evidence warning

Historical evidence supporting the RC1 paper replacement improved recall but did not establish the target precision:

```text
v3.3.35 >=20% high movers                   = 66 symbols
ARMED before +4% but never READY            = 42
V4 historical recovered candidates          = 21
TP1_FIRST                                   = 11
STOP_FIRST                                  = 10
historical TP1 rate                          = 52.381%
frame / semantic mismatch                    = 0 in the replay
```

This evidence justified testing the structural correction as the next forward PAPER owner. It does not authorize live-money trading.

The active RC1 forward cohort must be evaluated independently. Current evaluation gates remain:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

## Cutover chronology

Strategy cutover:

```text
2026-08-13T08:08:14Z
v3.3.35 new decision ownership -> disabled
V4 RC1 -> discovery / WATCH / ARMED / paper READY / Telegram / settlement owner
```

Presentation-only cutover:

```text
2026-08-13T09:53:46Z
runtime patch -> 4.0.0-rc1.1-paper
strategy      -> remains 4.0.0-rc1-paper
cohort clock  -> remains 2026-08-13T08:08:14Z
```

Verified cutover invariants included:

```text
STRATEGY_VERSION_UNCHANGED=PASS
COHORT_CUTOVER_CONTINUITY=PASS
APP_SNAPSHOT_INTEGRITY=PASS
NO_OLD_RC1_DISCOVERY_CRON=PASS
NO_OLD_RC1_REARM_CRON=PASS
VERIFY_SINGLE_V4_RC1_1_OWNER=PASS
VERIFY_TELEGRAM_PRESENTATION_CONTRACT=PASS
LIVE_TRADING_FALSE=PASS
BLOCK_LIVE_ORDER_TRUE=PASS
```

## Runtime / storage

Current protected Spot paths:

```text
/home/coin_screener_v4_0_0_rc1_1   ACTIVE frozen runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 runtime / rollback history
/home/coin_screener_v3_3_35_package historical acceptance/evidence runtime
/home/bottrade-spot-sync            mutable Git workspace
```

Use:

```text
/mnt/spot/ext      temporary staging/replay/tmp
/mnt/spot/backup   retained rollback/config/audit/release evidence
```

## Documentation policy

Every material Spot repair or feature must update `CHANGELOG.md`, evaluate/update `README.md` and this release manifest, and synchronize all affected domain documentation in the same branch/PR before deployment.

See [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md).
