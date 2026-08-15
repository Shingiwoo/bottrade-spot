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
| Entry timing forensic execution effect | `NONE` |
| RC2 fast-entry replay V1 | `ACTIVE SHADOW / RESEARCH — insufficient repair evidence` |
| RC2 multi-generation replay V2 | `ACTIVE SHADOW / RESEARCH` |
| RC2 multi-generation replay execution effect | `NONE` |

## Active paper strategy

`4.0.0-rc1-paper` remains the active paper strategy family. Its material V4 correction is generation-scoped continuation/rearm semantics:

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

RC1.1 is a presentation-only runtime patch. It restores the approved compact Indonesian Telegram contract:

```text
🚀 PEMANTAUAN AWAL
  🔵 MENUNGGU TRIGGER
  🟠 MENUNGGU KONFIRMASI

🔥 SIAP ENTRY #<SIGNAL_ID>

⚙️ SISTEM
```

`🔥 SIAP ENTRY` remains PAPER-only. Internal generation/version/debug text stays outside the user trading topic.

## ACTIVE SHADOW / RESEARCH — entry timing forensic

`SPOT_V4_ENTRY_TIMING_FORENSIC_V1` consumes the frozen RC1 paper cohort read-only and does not alter runtime ownership.

Latest 2026-08-15 refresh supplied from the active RC1.1 runtime:

```text
FROZEN                  = 19
TP1_FIRST               = 6
STOP_FIRST              = 11
WINDOW_OPEN             = 2
RESOLVED TP1/STOP       = 17
CANONICAL TP1 RATE      = 35.294118%
REPAIR CONTROLS         = 2
UNRESOLVED STOP CASES   = 9
DIRECTION FAILURE FINAL = 0 (bounded post-stop windows not complete)
```

Research policy:

```text
TP1_FIRST
  -> KEEP_RC1_WINNER_PATH
  -> preserve as successor regression control

STOP_FIRST + original TP1 reached later
  -> REPAIR_LATE_OR_TIGHT_EXECUTION
  -> investigate earlier entry and invalidation geometry

STOP_FIRST + bounded window complete + weak recovery
  -> DIRECTION_FAILURE_CANDIDATE
  -> successor must find ex-ante rejection evidence before READY

WINDOW_OPEN / ambiguous / no-fill
  -> no forced direction conclusion
```

The forensic checks 1m/3m/5m/15m rising EMA13 hold-4 timing before RC1 READY. These probes are diagnostic and are **not promoted** as READY semantics.

See [`docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md`](docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md).

## ACTIVE SHADOW / RESEARCH — RC2 fast-entry replay V1

`SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1` tested lower-timeframe timing against the latest mature structural generation before each frozen RC1 READY.

Validated VPS evidence:

```text
DOCUMENTATION_SYNC = PASS
TARGETED_TESTS     = 38 passed
FULL_REGRESSION    = 747 passed
FRAME_ERRORS       = 0
```

Replay result:

```text
FAST_1M_HOLD4_W15
  WINNER_REGRESSION_STOP_COUNT = 0
  REPAIR_CONVERTED_TO_TP1      = 0

FAST_3M_HOLD4_W30
  WINNER_REGRESSION_STOP_COUNT = 0
  REPAIR_CONVERTED_TO_TP1      = 0

FAST_EARLIEST_1M3M
  WINNER_REGRESSION_STOP_COUNT = 0
  REPAIR_CONVERTED_TO_TP1      = 0
```

V1 therefore did not establish a repair policy and did not justify RC2 cutover. The SNDK and ROBO repair-control drill-down showed that the latest-generation anchor occurred only minutes before RC1 READY and did not test the earlier structural opportunities identified by the forensic.

See [`docs/SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md`](docs/SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md).

## ACTIVE SHADOW / RESEARCH — RC2 multi-generation fast-entry replay V2

`SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2` changes the research candidate-selection scope only:

```text
all mature raw structural generations
inside bounded pre-READY lookback
        ↓
confirmed higher-low must exist before trigger
        ↓
FAST_1M_HOLD4_W15 / FAST_3M_HOLD4_W30
bound to the same generation
        ↓
full point-in-time room / support / SL / risk / SMC /
volume confirmation / anti-chase recomputation
        ↓
earliest qualified candidate by timestamp only
```

Future TP/SL outcome is not used for candidate selection. RC1 `TP1_FIRST` signals remain hard regression controls. Any V2 takeover that produces `STOP_FIRST` on an RC1 winner rejects the corresponding policy for successor design.

V2 does not relax volume confirmation, room minimum, risk cap, SMC direction, or anti-chase. Wrong-direction rejection remains a separate ex-ante problem.

See [`docs/SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2.md`](docs/SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2.md).

## Not promoted / research only

The following are not active hard strategy changes unless a successor version explicitly promotes them:

```text
VOLUME_RATIO_GE_1_5_HARD_GATE      = HOLD / NOT PROMOTED
SUPPORT_15M_ONLY_HARD_PREFERENCE   = HOLD / NOT PROMOTED
RISK_CAP_CHANGE                    = HOLD / NOT PROMOTED
ROOM_THRESHOLD_CHANGE              = HOLD / NOT PROMOTED
CHASE_THRESHOLD_TIGHTENING         = HOLD / NOT PROMOTED
EMA13_1M_3M_DIRECT_READY           = HOLD / NOT PROMOTED
RC2_FAST_ENTRY_POLICY_V1           = HOLD / INSUFFICIENT REPAIR EVIDENCE
RC2_MULTI_GENERATION_POLICY_V2     = ACTIVE SHADOW / RESEARCH ONLY
MARKET_INTELLIGENCE_READY_GATE     = HOLD / NOT PROMOTED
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

The active RC1 forward cohort must be evaluated independently. Current live-promotion evaluation gates remain:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

The timing forensic and RC2 replays may justify a narrow successor PAPER correction before those live-promotion thresholds are met, but only after tests and point-in-time replay show that the correction preserves good RC1 signals, repairs identified execution failures, and does not use future outcome in selection.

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

The timing-forensic and RC2 replay branches do not perform a cutover and do not reset the cohort.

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

Timing-forensic and RC2 replay reports belong under `/mnt/spot/ext/replay` until an evidence artifact is intentionally retained.

## Documentation policy

Every material Spot repair or feature must update `CHANGELOG.md`, evaluate/update `README.md` and this release manifest, and synchronize all affected domain documentation in the same branch/PR before deployment.

See [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md).